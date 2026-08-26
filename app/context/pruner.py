"""Model-free middle-pruning for oversized context items.

Adapted from DeepCode's `core/agent_runtime/pruner.py` ("dsh's
compaction-tool-result-pruner"). The original prunes oversized *tool
results* in an agent's message history; Acenvers-AI does not have that loop,
but it has the same underlying problem: `ContextEngine.build()` assembles
evidence, research, methods, and acenvers catalog items into one payload sent
to the model provider, and any single item (a long research excerpt, a big
structured Core response) can dominate the request with no bound beyond the
per-source character caps already in `app/core/settings.py`
(`research_max_chars_per_source`, etc). Those caps are set once per source
type; this prunes per-item, after assembly, regardless of source.

Design carried over unchanged from DeepCode's version:
- Selection is purely by size: any string field over `threshold_chars`
  qualifies, no source-type allowlist.
- Convergent by construction: `head_chars + len(marker) + tail_chars` is
  enforced to sit under `threshold_chars`, so pruning an already-pruned
  value is a no-op.
- Model-free: this never calls a provider. It is a cheap first pass that
  runs before anything reaches `ModelRouter.generate()`.

What's different from the DeepCode original: it operates on `Evidence.summary`
and catalog-item dict string fields, not chat-history tool-result messages,
and it emits a bus event so pruning shows up in trace replay (Acenvers-AI's
"every investigation is replayable" contract — silently truncating context
the model reasoned over would undermine that).
"""

from __future__ import annotations

from dataclasses import dataclass

from app.core.contracts import Evidence
from app.observability.bus import bus

PRUNE_MARKER = "\n\n[... content middle pruned for length ...]\n\n"


@dataclass(frozen=True, slots=True)
class ContextPruner:
    threshold_chars: int = 6000
    head_chars: int = 3000
    tail_chars: int = 800
    marker: str = PRUNE_MARKER

    def __post_init__(self) -> None:
        if self.threshold_chars <= 0 or self.head_chars < 0 or self.tail_chars < 0:
            raise ValueError("pruner: threshold must be positive and head/tail non-negative")
        replacement_chars = self.head_chars + len(self.marker) + self.tail_chars
        if replacement_chars > self.threshold_chars:
            raise ValueError(
                f"pruner: head+marker+tail ({replacement_chars}) must stay under "
                f"threshold_chars ({self.threshold_chars}), or a pruned value would "
                "re-qualify for pruning on the next pass"
            )

    def prune_text(self, value: str) -> tuple[str, bool]:
        if len(value) <= self.threshold_chars:
            return value, False
        head = value[: self.head_chars]
        tail = value[-self.tail_chars :] if self.tail_chars else ""
        return head + self.marker + tail, True

    def prune_evidence(
        self, items: list[Evidence], *, trace_id: str | None = None, conversation_id: str | None = None
    ) -> list[Evidence]:
        pruned_count = 0
        result: list[Evidence] = []
        for item in items:
            new_summary, was_pruned = self.prune_text(item.summary)
            if was_pruned:
                pruned_count += 1
                result.append(item.model_copy(update={"summary": new_summary}))
            else:
                result.append(item)
        if pruned_count:
            bus.publish(
                "retrieval",
                "context.pruned",
                {"kind": "evidence", "items_pruned": pruned_count, "total_items": len(items)},
                trace_id=trace_id,
                conversation_id=conversation_id,
            )
        return result

    def prune_catalog_items(
        self,
        items: list[dict],
        *,
        text_fields: tuple[str, ...] = ("summary", "content", "description"),
        trace_id: str | None = None,
        conversation_id: str | None = None,
    ) -> list[dict]:
        pruned_count = 0
        result: list[dict] = []
        for item in items:
            updated = dict(item)
            item_pruned = False
            for field_name in text_fields:
                value = updated.get(field_name)
                if isinstance(value, str):
                    new_value, was_pruned = self.prune_text(value)
                    if was_pruned:
                        updated[field_name] = new_value
                        item_pruned = True
            if item_pruned:
                pruned_count += 1
            result.append(updated)
        if pruned_count:
            bus.publish(
                "retrieval",
                "context.pruned",
                {"kind": "catalog_items", "items_pruned": pruned_count, "total_items": len(items)},
                trace_id=trace_id,
                conversation_id=conversation_id,
            )
        return result


context_pruner = ContextPruner()
