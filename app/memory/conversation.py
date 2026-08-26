from __future__ import annotations

from dataclasses import dataclass
from threading import Lock

from app.core.settings import settings


@dataclass(frozen=True)
class Turn:
    role: str
    content: str


class ConversationMemory:
    """Bounded in-process short-term memory; production persistence belongs behind the same interface."""

    def __init__(self, max_turns: int | None = None, max_chars_per_turn: int | None = None) -> None:
        self.max_turns = max_turns or settings.memory_max_turns
        self.max_chars_per_turn = max_chars_per_turn or settings.memory_max_chars_per_turn
        self._data: dict[str, list[Turn]] = {}
        self._lock = Lock()

    def append(self, conversation_id: str, role: str, content: str) -> None:
        bounded = content[: self.max_chars_per_turn]
        with self._lock:
            turns = self._data.setdefault(conversation_id, [])
            turns.append(Turn(role=role, content=bounded))
            self._data[conversation_id] = turns[-self.max_turns :]

    def get(self, conversation_id: str) -> list[Turn]:
        with self._lock:
            return list(self._data.get(conversation_id, []))

    def clear(self, conversation_id: str) -> None:
        with self._lock:
            self._data.pop(conversation_id, None)


memory = ConversationMemory()
