from pydantic import BaseModel, Field


class RegulatoryObligation(BaseModel):
    jurisdiction: str
    sector: str
    regulator: str
    framework: str
    obligation_id: str
    title: str
    requirement_summary: str
    controls: list[str] = Field(default_factory=list)
    evidence_types: list[str] = Field(default_factory=list)
    effective_from: str | None = None
    effective_to: str | None = None
    source_uri: str | None = None


class RegulatoryQuery(BaseModel):
    jurisdiction: str | None = None
    sector: str | None = None
    framework: str | None = None
    topic: str | None = None
