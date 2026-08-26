"""Advisory loop-breaker for Acenvers-AI's investigation loop.

Adapted from DeepCode's `core/agent_runtime/repeat_guard.py`. The original
watches a stream of tool calls for runs of identical calls. Acenvers-AI's
`Orchestrator.respond()` has a narrower but analogous loop: when
`response_plan.investigation_loop` is true, it calls the model up to
`max_iterations` times, re-verifying each answer and retrying on
`verification.retry_recommended`. Nothing currently checks whether those
retries are actually converging — a model that produces the same
unverifiable answer (or fails on the same finding code) every iteration
burns the full iteration budget for no gain.

Kept from the original's design: this is advisory, not a hard stop. It never
blocks a call or forces early termination — `max_iterations` and
`verification.accepted` remain the only hard stops. It just detects the
pattern and returns guidance text the orchestrator can inject into the next
iteration's payload (`reasoning_instruction` / a new `loop_guidance` field),
the same way a human reviewer would say "you tried this already, try
something else" instead of silently cutting the agent off.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class IterationSignature:
    finding_codes: tuple[str, ...]
    score_bucket: int  # verification.score rounded to nearest 0.05, so near-identical scores collapse together


@dataclass
class RepeatGuard:
    """Tracks verification outcomes across the iterations of a single `respond()` call."""

    history: list[IterationSignature] = field(default_factory=list)

    def record(self, finding_codes: list[str], score: float) -> str | None:
        """Record one iteration's outcome; return advisory guidance if a repeat is detected.

        Returns None when nothing looks stuck. Returns a short instruction
        string when the same finding codes (or the same score, rounded) have
        now repeated on consecutive iterations — meaning the previous retry
        did not actually change anything material.
        """
        signature = IterationSignature(finding_codes=tuple(sorted(finding_codes)), score_bucket=round(score / 0.05))
        self.history.append(signature)
        if len(self.history) < 2:
            return None

        previous = self.history[-2]
        if signature == previous:
            if signature.finding_codes:
                return (
                    "The previous iteration failed verification for the exact same reasons: "
                    f"{', '.join(signature.finding_codes)}. Repeating the same reasoning will fail again. "
                    "Either gather different evidence, narrow the claim, or state the limitation explicitly "
                    "instead of retrying the same answer shape."
                )
            return (
                "The previous iteration scored the same as this one with no new findings resolved. "
                "Try a materially different approach (different evidence, narrower claim, or explicit "
                "limitation) rather than rephrasing the same answer."
            )
        return None

    def repeat_count(self) -> int:
        """How many consecutive trailing iterations share the same signature."""
        if not self.history:
            return 0
        count = 1
        last = self.history[-1]
        for signature in reversed(self.history[:-1]):
            if signature == last:
                count += 1
            else:
                break
        return count
