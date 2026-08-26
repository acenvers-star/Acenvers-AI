from typing import Literal

from pydantic import BaseModel, Field, HttpUrl

TrustTier = Literal["authoritative", "primary", "secondary"]


class ResearchSource(BaseModel):
    source_id: str
    publisher: str
    title: str
    url: HttpUrl
    jurisdiction: str | None = None
    sector: str | None = None
    topics: list[str] = Field(default_factory=list)
    trust_tier: TrustTier = "primary"
    verified_at: str | None = None
    active: bool = True


APPROVED_SOURCE_CLASSES = [
    "regulator",
    "standards_body",
    "government_agency",
    "official_product_documentation",
    "peer_reviewed_research",
    "approved_vendor_research",
]
