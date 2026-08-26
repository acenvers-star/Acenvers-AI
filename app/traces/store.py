from threading import Lock

from app.traces.models import AITrace


class TraceStore:
    """Small in-process store for development; production persistence is a separate adapter boundary."""

    def __init__(self, max_items: int = 2048) -> None:
        self.max_items = max_items
        self._items: dict[str, AITrace] = {}
        self._lock = Lock()

    def put(self, trace: AITrace) -> None:
        with self._lock:
            self._items[trace.trace_id] = trace
            if len(self._items) > self.max_items:
                oldest = next(iter(self._items))
                self._items.pop(oldest, None)

    def get(self, trace_id: str) -> AITrace | None:
        with self._lock:
            return self._items.get(trace_id)


trace_store = TraceStore()
