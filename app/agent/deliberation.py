from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class DeliberationPlan:
    objective: str
    subproblems: tuple[str, ...]
    success_criteria: tuple[str, ...]
    evidence_priorities: tuple[str, ...]
    uncertainties: tuple[str, ...]
    contradiction_checks: tuple[str, ...]
    stop_conditions: tuple[str, ...]


def build_deliberation(context: dict[str, Any]) -> DeliberationPlan:
    task = context.get("task_type", "answer")
    scope = context.get("scope", "general")
    message = str(context.get("message", "")).strip()
    entities = tuple(context.get("entities", []))
    evidence = context.get("evidence", []) or []

    if task == "technical_troubleshooting":
        objective = f"Find the most likely root cause and safest fix for: {message}"
        subproblems = (
            "Reconstruct the observed symptom and expected behavior.",
            "Generate competing root-cause hypotheses across frontend, backend, configuration, CI/CD, and deployment.",
            "Map each hypothesis to observable evidence and disconfirming evidence.",
            "Choose the smallest safe remediation, then define how to verify it.",
        )
        success = ("Root cause is evidence-supported.", "Fix is actionable and scoped.", "Verification steps are explicit.")
        priorities = ("fresh runtime/CI/deployment evidence", "recent code/config changes", "direct repository evidence", "authoritative documentation")
    elif task == "security_finding":
        objective = f"Assess the security finding and produce a defensible remediation path for: {message}"
        subproblems = (
            "Determine whether the suspected weakness is actually present.",
            "Identify the affected trust boundary, asset, attack path, and preconditions.",
            "Estimate impact and exploitability without overstating certainty.",
            "Correlate the finding with code, configuration, CI, and compensating controls.",
            "Define remediation and post-fix verification.",
        )
        success = ("Finding is evidence-grounded.", "Impact is scoped.", "Remediation is prioritized.", "Residual risk is stated.")
        priorities = ("direct code/config evidence", "fresh execution/CI evidence", "authoritative security guidance", "historical context")
    elif task in {"recommendation", "comparison"}:
        objective = f"Provide a decision-ready recommendation for: {message}"
        subproblems = (
            "Extract explicit decision criteria and constraints.",
            "Compare realistic alternatives against those criteria.",
            "Identify trade-offs, failure modes, costs, and operational implications.",
            "Recommend one path and explain when a different path would be better.",
        )
        success = ("Criteria are explicit.", "Alternatives are fairly compared.", "Recommendation is justified.")
        priorities = ("first-party requirements", "authoritative external evidence", "operational constraints", "risk/cost evidence")
    elif scope in {"research", "mixed"}:
        objective = f"Answer the research question with authoritative, scope-correct evidence: {message}"
        subproblems = (
            "Resolve jurisdiction, sector, date, and framework scope.",
            "Collect the closest authoritative sources.",
            "Cross-check material claims and identify conflicts.",
            "Separate current facts from interpretation and recommendation.",
        )
        success = ("Scope is explicit.", "Material claims are supported.", "Conflicts are disclosed.", "Freshness is assessed.")
        priorities = ("authoritative sources matching scope", "primary/first-party evidence", "recent updates", "secondary interpretation")
    else:
        objective = f"Answer the user's question accurately and usefully: {message}"
        subproblems = (
            "Identify the user's actual intent and missing context.",
            "Use the strongest available context before general knowledge.",
            "Check whether the answer contains unsupported claims.",
        )
        success = ("Direct answer first.", "No fabricated facts.", "Uncertainty is explicit when material.")
        priorities = ("direct supplied context", "first-party evidence", "authoritative references")

    uncertainties: list[str] = []
    if not evidence:
        uncertainties.append("No verified evidence is currently attached to the reasoning context.")
    if not entities and scope in {"first_party", "mixed"}:
        uncertainties.append("The target first-party entity may need clarification.")

    contradiction_checks = (
        "Do not treat a hypothesis as a confirmed fact.",
        "Prefer fresh direct evidence over stale or indirect evidence when they conflict.",
        "Do not merge unrelated jurisdictions, environments, tenants, or sectors.",
        "If two strong sources conflict, expose the conflict instead of silently choosing one.",
    )
    stop_conditions = (
        "Stop and state the limitation when the required evidence cannot be obtained safely.",
        "Stop before execution when authorization is absent for a modifying action.",
        "Do not claim verification until fresh verification evidence exists.",
    )
    return DeliberationPlan(objective, subproblems, success, priorities, tuple(uncertainties), contradiction_checks, stop_conditions)
