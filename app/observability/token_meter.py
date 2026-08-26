"""Heuristic token estimation for the payload sent to a model provider.

Adapted from DeepCode's `core/agent_runtime/token_meter.py`. Acenvers-AI
today budgets context by *characters* per source
(`research_max_chars_per_source`, `memory_max_chars_per_turn` in
`app/core/settings.py`), which bounds any single source but never measures
the size of the fully assembled payload `ModelRouter.generate()` actually
sends — the `base_context` dict built in `app/orchestration/engine.py`
(evidence + research + methods + acenvers + recent_turns + deliberation, all
together). A request can stay under every per-source cap and still be huge
in aggregate.

This keeps DeepCode's two-tier approach:
- `HeuristicTokenMeter`: fixed characters-per-token estimate (the same
  ballpark DeepCode uses when no provider-reported count is available).
  Rough by design — it doesn't know any given provider's real tokenizer.
- `estimate_payload`: walks the same `dict`/`list`/`str` shape
  `base_context` already has and sums estimated tokens, so this needs no
  changes to how the orchestrator builds context.

This does not truncate anything itself — see `app.context.pruner` for that.
It answers a narrower question: "is this request now big enough that
something should be pruned, or is a budget being silently exceeded", and
publishes that as a trace event so it is visible in replay rather than only
discovered when a provider rejects an oversized request.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.observability.bus import bus

_CHARS_PER_TOKEN = 4  # DeepCode's own fallback ratio when no tokenizer is available


@dataclass(frozen=True, slots=True)
class HeuristicTokenMeter:
    chars_per_token: int = _CHARS_PER_TOKEN

    def estimate_text(self, text: str) -> int:
        if not text:
            return 0
        return max(1, len(text) // self.chars_per_token)

    def estimate_value(self, value: object) -> int:
        if isinstance(value, str):
            return self.estimate_text(value)
        if isinstance(value, dict):
            return sum(self.estimate_value(v) for v in value.values())
        if isinstance(value, (list, tuple)):
            return sum(self.estimate_value(v) for v in value)
        if value is None or isinstance(value, (int, float, bool)):
            return 0
        # Fallback for pydantic models / unknown objects: stringify and estimate.
        return self.estimate_text(str(value))

    def estimate_payload(self, payload: dict) -> int:
        return self.estimate_value(payload)


token_meter = HeuristicTokenMeter()


def check_budget(
    payload: dict,
    *,
    budget_tokens: int,
    trace_id: str | None = None,
    conversation_id: str | None = None,
) -> tuple[int, bool]:
    """Estimate payload size and publish a trace event; never raises or truncates.

    Returns (estimated_tokens, over_budget). Callers decide what to do when
    `over_budget` is True (e.g. run `app.context.pruner` more aggressively,
    or just record it — deciding to hard-fail a request over budget is a
    product choice, not this function's job).
    """
    estimated = token_meter.estimate_payload(payload)
    over_budget = estimated > budget_tokens
    bus.publish(
        "model",
        "model.context_size",
        {"estimated_tokens": estimated, "budget_tokens": budget_tokens, "over_budget": over_budget},
        trace_id=trace_id,
        conversation_id=conversation_id,
    )
    return estimated, over_budget
