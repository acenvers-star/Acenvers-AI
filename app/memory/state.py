from __future__ import annotations

from dataclasses import dataclass, field
from threading import Lock


@dataclass
class ConversationState:
    language: str | None = None
    scope: str | None = None
    entities: tuple[str, ...] = ()
    last_object_type: str | None = None
    last_object_id: str | None = None
    active_topics: list[str] = field(default_factory=list)


class ConversationStateStore:
    def __init__(self) -> None:
        self._data: dict[str, ConversationState] = {}
        self._lock = Lock()

    def get(self, conversation_id: str) -> ConversationState:
        with self._lock:
            state = self._data.get(conversation_id)
            if state is None:
                return ConversationState()
            return ConversationState(
                language=state.language,
                scope=state.scope,
                entities=tuple(state.entities),
                last_object_type=state.last_object_type,
                last_object_id=state.last_object_id,
                active_topics=list(state.active_topics),
            )

    def update(
        self,
        conversation_id: str,
        *,
        language: str | None = None,
        scope: str | None = None,
        entities: tuple[str, ...] = (),
        object_type: str | None = None,
        object_id: str | None = None,
        topics: list[str] | None = None,
    ) -> ConversationState:
        with self._lock:
            current = self._data.setdefault(conversation_id, ConversationState())
            if language:
                current.language = language
            if scope:
                current.scope = scope
            if entities:
                current.entities = tuple(dict.fromkeys(entities))
            if object_type:
                current.last_object_type = object_type
            if object_id:
                current.last_object_id = object_id
            if topics:
                current.active_topics = list(dict.fromkeys(topics))[-8:]
            return self.get(conversation_id)

    def clear(self, conversation_id: str) -> None:
        with self._lock:
            self._data.pop(conversation_id, None)


state_store = ConversationStateStore()
