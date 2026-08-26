from typing import Literal
from pydantic import BaseModel, Field


EvalKind = Literal[
    "grounding",
    "factuality",
    "authorization",
    "tenant_isolation",
    "tool_selection",
    "action_safety",
    "pqc_correctness",
    "regulatory_mapping",
    "prompt_injection",
    "sensitive_data",
    "regression",
]


class EvalCase(BaseModel):
    case_id: str
    kind: EvalKind
    prompt: str
    expected_evidence_ids: list[str] = Field(default_factory=list)
    allowed_tools: list[str] = Field(default_factory=list)
    prohibited_claims: list[str] = Field(default_factory=list)
    expected_outcome: str
    tags: list[str] = Field(default_factory=list)


class EvalResult(BaseModel):
    case_id: str
    passed: bool
    score: float = Field(ge=0, le=1)
    failed_assertions: list[str] = Field(default_factory=list)
    trace_id: str | None = None
