"""Bounded sandbox for validating a prepared change before it becomes a real action.

`app/agent/tool_catalog.py` already declares the shape of this step:
`prepare_change` ("prepare a proposed code/configuration change without
executing it") followed by `verify_change` ("verify an applied change using
fresh evidence"). What did not exist yet was the boundary in between —
the "Bounded Tool / Approval Gate" box in Acenvers-AI's own trusted-runtime
diagram (README.md) — where a proposed remediation or PoC can actually be
*run* long enough to check it does what it claims, without that run being
the same thing as applying it to a real customer or internal system.

This is adapted from DeepCode's `core/harness/sandbox.py` concept (isolate,
resource-limit, capture output) but cut down to Acenvers-AI's narrower need:
short-lived, no-network, no-persistent-state validation of a single
prepared change, gated by `app.security.approval_gate` so nothing here can
run without a recorded approval when policy requires one.

Hard scope boundary: this sandbox never touches Acenvers-Core, a customer
tenant, or an internal system directly. It runs the prepared artifact in
isolation and returns an evidence-shaped result; a human (or a separate,
explicitly-authorized execution path) still decides whether to apply the
change for real. Wiring this to an actual container/subprocess isolation
backend is an infrastructure decision for wherever Acenvers-AI is deployed —
this module defines the contract and the approval boundary around it, not
the isolation technology itself.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Protocol
from uuid import uuid4

from app.observability.bus import bus
from app.security.approval_gate import ApprovalDenied, approval_gate


@dataclass(frozen=True)
class PreparedChange:
    change_id: str
    description: str
    artifact: str  # e.g. a diff, script, or config snippet — opaque to this module
    kind: str  # e.g. "remediation_script", "poc", "config_patch"


@dataclass(frozen=True)
class SandboxResult:
    change_id: str
    run_id: str
    started_at: datetime
    finished_at: datetime
    exit_ok: bool
    stdout_excerpt: str
    stderr_excerpt: str
    timed_out: bool


class SandboxRunner(Protocol):
    """The actual isolation backend (container, microVM, subprocess jail).

    Left unimplemented on purpose — see module docstring. Implement this
    against whatever isolation Acenvers-AI's deployment target provides
    before enabling real execution.
    """

    async def run(self, change: PreparedChange, *, timeout: float) -> tuple[bool, str, str]:
        """Execute the prepared change in isolation.

        Returns (exit_ok, stdout, stderr). Must enforce its own timeout,
        network isolation, and resource limits — this class only enforces
        the approval boundary and result shaping around whatever `run`
        returns.
        """
        ...


class SandboxNotConfigured(RuntimeError):
    pass


class BoundedSandbox:
    def __init__(self, runner: SandboxRunner | None = None, default_timeout: float = 30.0, max_output_chars: int = 4000) -> None:
        self._runner = runner
        self.default_timeout = default_timeout
        self.max_output_chars = max_output_chars

    async def validate(
        self,
        change: PreparedChange,
        *,
        approval_request_id: str | None,
        trace_id: str | None = None,
        tenant_id: str | None = None,
        timeout: float | None = None,
    ) -> SandboxResult:
        """Run a prepared change in isolation, but only if approval clears first.

        `approval_request_id` should be the id returned by
        `approval_gate.evaluate(...)` for the tool that produced this
        change. Pass `None` only for tools that never required approval in
        the first place (e.g. `tool.risk == "low"`); this function does not
        second-guess that — the policy/approval layer already decided it.
        """
        if approval_request_id is not None:
            approval_gate.execute_if_approved(approval_request_id)  # raises ApprovalDenied if not approved

        if self._runner is None:
            raise SandboxNotConfigured(
                "No SandboxRunner backend configured — implement SandboxRunner.run() "
                "against your deployment's isolation backend before enabling execution."
            )

        run_id = str(uuid4())
        started_at = datetime.now(timezone.utc)
        bus.publish(
            "tool_call",
            "sandbox.run_started",
            {"change_id": change.change_id, "run_id": run_id, "kind": change.kind},
            trace_id=trace_id,
            tenant_id=tenant_id,
        )

        effective_timeout = timeout or self.default_timeout
        timed_out = False
        try:
            exit_ok, stdout, stderr = await asyncio.wait_for(
                self._runner.run(change, timeout=effective_timeout), timeout=effective_timeout + 2
            )
        except asyncio.TimeoutError:
            exit_ok, stdout, stderr, timed_out = False, "", "sandbox run timed out", True

        finished_at = datetime.now(timezone.utc)
        result = SandboxResult(
            change_id=change.change_id,
            run_id=run_id,
            started_at=started_at,
            finished_at=finished_at,
            exit_ok=exit_ok,
            stdout_excerpt=stdout[: self.max_output_chars],
            stderr_excerpt=stderr[: self.max_output_chars],
            timed_out=timed_out,
        )
        bus.publish(
            "tool_result",
            "sandbox.run_finished",
            {"change_id": change.change_id, "run_id": run_id, "exit_ok": exit_ok, "timed_out": timed_out},
            trace_id=trace_id,
            tenant_id=tenant_id,
        )
        return result


# No runner configured by default: `validate()` raises `SandboxNotConfigured`
# until a real `SandboxRunner` is supplied, so this cannot silently no-op or
# silently execute unsandboxed code.
sandbox = BoundedSandbox(runner=None)
