"""Stateful approval workflow for high-risk Acenvers-AI tool actions.

``app.tools.policy.authorize`` already makes the *stateless* decision (given
this tool + these scopes + an `approved` flag, is the call allowed right
now). What was missing — and what DeepCode's ``core/application/approval_service.py``
has as a mature pattern — is the *stateful* half: turning "requires_approval"
into an actual pending request that a human can see, approve, or deny, with
every transition audited.

This module intentionally does not decide *how* an approval is delivered
(Slack, console UI, email) — it is the durable state machine underneath any
of those. It also intentionally does not grant itself elevated trust: nothing
here can bypass ``authorize()``; it only records what happened around it.

Every transition is published on ``app.observability.bus`` with
kind="approval", so it lands in trace replay automatically as long as the
caller passes a ``trace_id``.

Scope note: this module governs the *decision*, not execution. Actually
running a high-risk action against Acenvers-Core still goes through Core's own
delegated-authorization path (see app/main.py's `_bind_delegated_identity`).
An approval recorded here is a precondition, not a bypass of that boundary.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import Lock
from typing import Literal
from uuid import uuid4

from app.observability.bus import bus
from app.tools.policy import PolicyDecision, ToolDefinition, authorize

ApprovalStatus = Literal["pending", "approved", "denied", "expired"]


@dataclass
class ApprovalRequest:
    request_id: str
    tool_name: str
    risk: str
    operation: str
    requested_by: str
    tenant_id: str | None
    reason: str
    status: ApprovalStatus = "pending"
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    decided_at: datetime | None = None
    decided_by: str | None = None
    decision_reason: str | None = None
    trace_id: str | None = None


class ApprovalDenied(RuntimeError):
    pass


class ApprovalGate:
    """In-process approval registry.

    Production note: this is an in-memory store, same durability tier as
    ``app.traces.store.TraceStore`` today. Both need a persistence adapter
    (Core-backed or a dedicated table) before this is relied on across
    process restarts — flagged here rather than silently assumed away.
    """

    def __init__(self) -> None:
        self._requests: dict[str, ApprovalRequest] = {}
        self._lock = Lock()

    def evaluate(
        self,
        tool: ToolDefinition,
        scopes: set[str],
        *,
        requested_by: str,
        tenant_id: str | None = None,
        reason: str = "",
        trace_id: str | None = None,
    ) -> tuple[PolicyDecision, ApprovalRequest | None]:
        """Run the stateless policy check, then open a pending approval if needed.

        Returns the policy decision plus an ApprovalRequest when one was
        opened (None if the action was denied outright or needed no
        approval).
        """
        decision = authorize(tool, scopes, approved=False)
        if not decision.allowed:
            bus.publish(
                "policy",
                "policy.denied",
                {"tool": tool.name, "reason": decision.reason},
                trace_id=trace_id,
                tenant_id=tenant_id,
            )
            return decision, None

        if not decision.requires_approval:
            return decision, None

        request = ApprovalRequest(
            request_id=str(uuid4()),
            tool_name=tool.name,
            risk=tool.risk,
            operation=tool.operation,
            requested_by=requested_by,
            tenant_id=tenant_id,
            reason=reason or f"{tool.name} requires human approval ({tool.risk} risk)",
            trace_id=trace_id,
        )
        with self._lock:
            self._requests[request.request_id] = request
        bus.publish(
            "approval",
            "approval.requested",
            {"tool": tool.name, "risk": tool.risk, "status": "pending", "request_id": request.request_id},
            trace_id=trace_id,
            tenant_id=tenant_id,
        )
        return decision, request

    def decide(self, request_id: str, *, approved: bool, decided_by: str, reason: str = "") -> ApprovalRequest:
        with self._lock:
            request = self._requests.get(request_id)
            if request is None:
                raise KeyError(f"Unknown approval request: {request_id}")
            if request.status != "pending":
                raise ValueError(f"Approval request {request_id} is already {request.status}")
            request.status = "approved" if approved else "denied"
            request.decided_at = datetime.now(timezone.utc)
            request.decided_by = decided_by
            request.decision_reason = reason
        bus.publish(
            "approval",
            "approval.decided",
            {"request_id": request_id, "status": request.status, "decided_by": decided_by, "reason": reason},
            trace_id=request.trace_id,
            tenant_id=request.tenant_id,
        )
        return request

    def is_approved(self, request_id: str) -> bool:
        with self._lock:
            request = self._requests.get(request_id)
        return request is not None and request.status == "approved"

    def get(self, request_id: str) -> ApprovalRequest | None:
        with self._lock:
            return self._requests.get(request_id)

    def pending_for_tenant(self, tenant_id: str | None) -> list[ApprovalRequest]:
        with self._lock:
            return [r for r in self._requests.values() if r.status == "pending" and r.tenant_id == tenant_id]

    def execute_if_approved(self, request_id: str) -> None:
        """Convenience guard: raise unless the given request was approved.

        Call this immediately before actually running a gated action, so the
        approval check and the execution are never separated by code that
        could accidentally skip it.
        """
        request = self.get(request_id)
        if request is None:
            raise ApprovalDenied(f"No approval request found for {request_id}")
        if request.status != "approved":
            raise ApprovalDenied(f"Action blocked: approval request {request_id} is {request.status}, not approved")


approval_gate = ApprovalGate()
