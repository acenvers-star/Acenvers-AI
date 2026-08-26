"""Canonical trace models.

Previously this schema (kind-tagged events) lived here in ``models.py`` while
``app.traces.store`` actually imported a second, looser ``AITrace`` defined in
``app.traces.replay`` (name/payload only, no ``kind`` taxonomy). The two had
drifted apart silently. This file is now the single source of truth; a
replayable ``kind`` is required on every event so a trace can be reconstructed
and filtered (e.g. "show me every policy/approval event in this trace")
instead of being an opaque list of free-text names.

``AITrace.add(...)`` also publishes each event onto the observability bus, so
anything subscribing to ``app.observability.bus.bus`` (a future audit sink,
SIEM forwarder, admin activity view) receives it without the caller doing
anything extra.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from app.observability.bus import bus

TraceEventKind = Literal[
    "request",
    "retrieval",
    "evidence",
    "model",
    "tool_call",
    "tool_result",
    "policy",
    "approval",
    "response",
    "error",
]

# Best-effort inference from the free-text event names already used
# throughout app/orchestration/engine.py, so existing call sites
# (`trace.add("request.received", {...})`) do not need to change.
_KIND_PREFIXES: tuple[tuple[str, TraceEventKind], ...] = (
    ("request.", "request"),
    ("context.", "retrieval"),
    ("deliberation.", "model"),
    ("answer.", "model"),
    ("model.", "model"),
    ("tool_call.", "tool_call"),
    ("tool_result.", "tool_result"),
    ("policy.", "policy"),
    ("approval.", "approval"),
    ("response.", "response"),
    ("error.", "error"),
)


def infer_kind(name: str) -> TraceEventKind:
    for prefix, kind in _KIND_PREFIXES:
        if name.startswith(prefix):
            return kind
    return "response"


class TraceEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    kind: TraceEventKind
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    name: str
    metadata: dict[str, str | int | float | bool | None] = Field(default_factory=dict)


class AITrace(BaseModel):
    trace_id: str
    conversation_id: str
    model_provider: str | None = None
    model_name: str | None = None
    tenant_id: str | None = None
    events: list[TraceEvent] = Field(default_factory=list)
    replayable: bool = True

    # Kept for backward compatibility with call sites written against the
    # older `AITrace(..., model="...")` constructor.
    def __init__(self, **data: object) -> None:
        if "model" in data and "model_name" not in data:
            data["model_name"] = data.pop("model")
        else:
            data.pop("model", None)
        super().__init__(**data)

    def add(self, name: str, metadata: dict | None = None, kind: TraceEventKind | None = None) -> None:
        resolved_kind = kind or infer_kind(name)
        event = TraceEvent(kind=resolved_kind, name=name, metadata=metadata or {})
        self.events.append(event)
        bus.publish(
            resolved_kind,
            name,
            dict(metadata or {}),
            trace_id=self.trace_id,
            conversation_id=self.conversation_id,
            tenant_id=self.tenant_id,
        )
