from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ToolSpec:
    name: str
    purpose: str
    read_only: bool
    requires_authorization: bool
    executable: bool = False


TOOLS: dict[str, ToolSpec] = {
    "retrieve_context": ToolSpec("retrieve_context", "Retrieve first-party or approved research context", True, False),
    "retrieve_evidence": ToolSpec("retrieve_evidence", "Collect evidence relevant to the active question", True, False),
    "cross_check_sources": ToolSpec("cross_check_sources", "Cross-check claims against independent authoritative evidence", True, False),
    "assess_freshness": ToolSpec("assess_freshness", "Assess evidence recency and stale-context risk", True, False),
    "verify_claims": ToolSpec("verify_claims", "Check material claims against supplied evidence and context", True, False),
    "inspect_repository": ToolSpec("inspect_repository", "Inspect an authorized repository structure and files", True, True),
    "inspect_code": ToolSpec("inspect_code", "Inspect source code for defects, design issues and security findings", True, True),
    "inspect_ci": ToolSpec("inspect_ci", "Inspect CI workflows, runs, checks and failure evidence", True, True),
    "inspect_deployment": ToolSpec("inspect_deployment", "Inspect deployment state and deployment evidence", True, True),
    "inspect_configuration": ToolSpec("inspect_configuration", "Inspect configuration relevant to a reported issue", True, True),
    "compare_change": ToolSpec("compare_change", "Compare changes across commits or revisions", True, True),
    "correlate_finding": ToolSpec("correlate_finding", "Correlate security findings with code, configuration and evidence", True, True),
    "compare_options": ToolSpec("compare_options", "Compare alternatives against explicit decision criteria", True, False),
    "assess_risk": ToolSpec("assess_risk", "Assess impact, likelihood and residual risk", True, False),
    "prepare_change": ToolSpec("prepare_change", "Prepare a proposed code/configuration change without executing it", False, True),
    "verify_change": ToolSpec("verify_change", "Verify an applied change using fresh evidence", True, True),
}


def get_tool(name: str) -> ToolSpec | None:
    return TOOLS.get(name)


def available_tools(names: tuple[str, ...]) -> tuple[ToolSpec, ...]:
    return tuple(TOOLS[name] for name in names if name in TOOLS and TOOLS[name].executable)
