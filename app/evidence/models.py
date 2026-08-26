from datetime import datetime
from pydantic import BaseModel, Field


class EvidenceRecord(BaseModel):
    source: str
    object_id: str
    object_type: str
    summary: str
    observed_at: datetime | None = None
    ingested_at: datetime | None = None
    expires_at: datetime | None = None
    citation_uri: str | None = None
    provenance: dict[str, str] = Field(default_factory=dict)
    confidence: float = Field(ge=0, le=1)

    @property
    def is_fresh(self) -> bool | None:
        if self.expires_at is None:
            return None
        return self.expires_at > datetime.now(self.expires_at.tzinfo)
