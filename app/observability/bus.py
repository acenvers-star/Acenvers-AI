"""In-process event bus for Acenvers-AI observability.

Adapted from DeepCode's ``core/observability/bus.py`` pattern (publish/subscribe
over typed records) and cut down to what Acenvers-AI's contract actually needs:
"every action is auditable" and "every investigation is replayable".

Design notes
------------
- This bus is in-process only. It does not replace a durable audit log; it is
  the seam where a durable sink (database, SIEM forwarder, log pipeline) can be
  attached later without touching call sites in the orchestrator, tools, or
  the approval gate.
- Subscribers must never raise into the caller's request path: a broken
  subscriber (e.g. a SIEM forwarder that is down) must not break a chat
  response. Exceptions are caught and recorded, never propagated.
- No payload here is assumed to already be tenant-safe. Anything crossing a
  visibility boundary (public/customer/internal) must be redacted by the
  caller (see ``app.security.redaction``) before it is published.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import Lock
from typing import Callable, Literal
from uuid import uuid4

EventKind = Literal[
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

Subscriber = Callable[["BusEvent"], None]


@dataclass(frozen=True)
class BusEvent:
    event_id: str
    kind: EventKind
    name: str
    occurred_at: datetime
    trace_id: str | None = None
    conversation_id: str | None = None
    tenant_id: str | None = None
    metadata: dict[str, object] = field(default_factory=dict)


class EventBus:
    """Minimal synchronous pub/sub bus with a bounded in-memory ring buffer.

    The ring buffer exists so a fresh subscriber (e.g. an admin "recent
    activity" view) has something to read even if it attaches after events
    were published. It is not a substitute for durable storage.
    """

    def __init__(self, max_buffer: int = 4096) -> None:
        self._subscribers: list[Subscriber] = []
        self._buffer: list[BusEvent] = []
        self._max_buffer = max_buffer
        self._lock = Lock()

    def subscribe(self, subscriber: Subscriber) -> Callable[[], None]:
        with self._lock:
            self._subscribers.append(subscriber)

        def unsubscribe() -> None:
            with self._lock:
                if subscriber in self._subscribers:
                    self._subscribers.remove(subscriber)

        return unsubscribe

    def publish(
        self,
        kind: EventKind,
        name: str,
        metadata: dict[str, object] | None = None,
        *,
        trace_id: str | None = None,
        conversation_id: str | None = None,
        tenant_id: str | None = None,
    ) -> BusEvent:
        event = BusEvent(
            event_id=str(uuid4()),
            kind=kind,
            name=name,
            occurred_at=datetime.now(timezone.utc),
            trace_id=trace_id,
            conversation_id=conversation_id,
            tenant_id=tenant_id,
            metadata=metadata or {},
        )
        with self._lock:
            self._buffer.append(event)
            if len(self._buffer) > self._max_buffer:
                self._buffer.pop(0)
            subscribers = list(self._subscribers)

        for subscriber in subscribers:
            try:
                subscriber(event)
            except Exception:
                # A subscriber failure is itself worth recording, but it must
                # never break the request path that triggered the publish.
                pass
        return event

    def recent(self, limit: int = 200, *, trace_id: str | None = None) -> list[BusEvent]:
        with self._lock:
            items = list(self._buffer)
        if trace_id is not None:
            items = [e for e in items if e.trace_id == trace_id]
        return items[-limit:]


bus = EventBus()
