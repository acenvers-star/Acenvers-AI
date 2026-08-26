from dataclasses import dataclass
from typing import Literal


RiskClass = Literal["low", "medium", "high", "critical"]
Mode = Literal["read", "write"]


@dataclass(frozen=True)
class ToolSpec:
    name: str
    mode: Mode
    risk: RiskClass
    scopes: tuple[str, ...]
    approval_required: bool


TOOLS: dict[str, ToolSpec] = {
    "security.get_posture": ToolSpec("security.get_posture", "read", "low", ("security:read",), False),
    "security.get_finding": ToolSpec("security.get_finding", "read", "low", ("security:read",), False),
    "pqc.get_readiness": ToolSpec("pqc.get_readiness", "read", "low", ("pqc:read",), False),
    "regulatory.search": ToolSpec("regulatory.search", "read", "low", ("regulatory:read",), False),
    "work.create_remediation": ToolSpec("work.create_remediation", "write", "medium", ("work:write",), True),
    "security.rotate_credential": ToolSpec("security.rotate_credential", "write", "high", ("security:write",), True),
    "production.change": ToolSpec("production.change", "write", "critical", ("production:write",), True),
}


def get_tool(name: str) -> ToolSpec:
    try:
        return TOOLS[name]
    except KeyError as exc:
        raise ValueError(f"Unknown Acenvers-AI tool: {name}") from exc
