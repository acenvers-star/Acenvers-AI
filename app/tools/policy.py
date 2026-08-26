from typing import Literal
from pydantic import BaseModel


Risk = Literal["low", "medium", "high", "critical"]
Operation = Literal["read", "draft", "write", "destructive"]


class ToolDefinition(BaseModel):
    name: str
    description: str
    operation: Operation
    risk: Risk
    required_scopes: list[str]
    requires_human_approval: bool = False
    audit_event: str


class PolicyDecision(BaseModel):
    allowed: bool
    requires_approval: bool = False
    reason: str


SCOPE_ALIASES = {
    "security:read": "risk:read",
    "pqc:read": "crypto:read",
    "regulatory:read": "compliance:read",
}


def _effective_scopes(scopes: set[str]) -> set[str]:
    normalized = set(scopes)
    for alias, canonical in SCOPE_ALIASES.items():
        if canonical in scopes:
            normalized.add(alias)
    return normalized


def authorize(tool: ToolDefinition, scopes: set[str], approved: bool = False) -> PolicyDecision:
    if tool.operation in {"write", "destructive"} and tool.risk in {"high", "critical"} and not tool.requires_human_approval:
        return PolicyDecision(False, reason="High/critical write actions must declare explicit approval")
    effective = _effective_scopes(scopes)
    missing = [scope for scope in tool.required_scopes if scope not in effective]
    if missing:
        return PolicyDecision(False, reason=f"Missing required scopes: {', '.join(missing)}")
    if tool.requires_human_approval and not approved:
        return PolicyDecision(True, requires_approval=True, reason="Explicit human approval required")
    return PolicyDecision(True, reason="Policy permits the operation")
