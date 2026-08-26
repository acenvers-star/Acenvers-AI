"""Trace replay.

This module used to duplicate the `AITrace`/`TraceEvent` models that live in
`app.traces.models` (with a different, incompatible field set). That
duplication is fixed — `app.traces.models` is canonical now. What belongs in
a file called `replay.py` is replay logic, so that is what this module
provides: turning a stored `AITrace` back into an ordered, human-readable
reconstruction of what happened during an investigation, per the Acenvers-AI
contract "every investigation is replayable".

Backward-compat: `AITrace` and `TraceEvent` are re-exported here so any
existing `from app.traces.replay import AITrace` import keeps working.
"""

from __future__ import annotations

from pydantic import BaseModel

from app.traces.models import AITrace, TraceEvent, TraceEventKind  # noqa: F401 (re-export)


class ReplayStep(BaseModel):
    index: int
    kind: TraceEventKind
    name: str
    occurred_at: str
    summary: str
    metadata: dict[str, str | int | float | bool | None]


class ReplayResult(BaseModel):
    trace_id: str
    conversation_id: str
    model_provider: str | None
    model_name: str | None
    step_count: int
    steps: list[ReplayStep]
    kinds_present: list[TraceEventKind]


def _summarize(kind: TraceEventKind, name: str, metadata: dict) -> str:
    if kind == "policy":
        reason = metadata.get("reason")
        return f"Policy decision: {name}" + (f" — {reason}" if reason else "")
    if kind == "approval":
        return f"Approval event: {name}" + (
            f" (status={metadata['status']})" if "status" in metadata else ""
        )
    if kind == "tool_call":
        return f"Tool invoked: {metadata.get('tool', name)}"
    if kind == "tool_result":
        return f"Tool result: {metadata.get('tool', name)}"
    if kind == "evidence":
        return f"Evidence collected: {metadata.get('source', name)}"
    if kind == "error":
        return f"Error: {metadata.get('message', name)}"
    return name


def replay(trace: AITrace) -> ReplayResult:
    """Reconstruct an ordered, explainable timeline for a stored trace.

    This does not re-run any model call or tool — it is a deterministic
    read-side reconstruction of what the orchestrator already recorded. It
    exists so an internal reviewer (or an incident post-mortem) can answer
    "what evidence did the AI see, what did it decide, and why" without
    re-executing anything against live systems.
    """
    steps = [
        ReplayStep(
            index=i,
            kind=event.kind,
            name=event.name,
            occurred_at=event.occurred_at.isoformat(),
            summary=_summarize(event.kind, event.name, event.metadata),
            metadata=event.metadata,
        )
        for i, event in enumerate(trace.events)
    ]
    kinds_present = sorted({s.kind for s in steps})
    return ReplayResult(
        trace_id=trace.trace_id,
        conversation_id=trace.conversation_id,
        model_provider=trace.model_provider,
        model_name=trace.model_name,
        step_count=len(steps),
        steps=steps,
        kinds_present=kinds_present,
    )
