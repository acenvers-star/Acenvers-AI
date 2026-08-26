from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field


Intent = Literal["ask", "investigate", "explain", "recommend", "act", "public_research"]
Freshness = Literal["fresh", "stale", "unknown", "unavailable"]
Risk = Literal["low", "medium", "high", "critical"]
Mode = Literal["public", "public_research", "customer", "internal"]
AccessTier = Literal["public_general", "public_specific", "customer_authorized", "internal_authorized"]
Visibility = Literal["public", "customer", "internal"]
ResponseStyle = Literal["natural_conversation", "research_explainer", "investigation", "recommendation"]
Depth = Literal["brief", "standard", "comprehensive"]
LanguageCode = Literal["en", "id", "ja", "ko", "zh", "ar", "es", "fr"]


class ChatContext(BaseModel):
    tenant_id: str | None = None
    workspace: str | None = None
    object_type: str | None = None
    object_id: str | None = None
    jurisdiction: str | None = None
    sector: str | None = None
    framework: str | None = None
    language_requested: str | None = None
    language_detected: LanguageCode | None = None
    locale: str | None = None
    mode: Mode | None = None
    access_tier: AccessTier | None = None
    response_style: ResponseStyle | None = None
    depth: Depth | None = None
    filters: dict[str, str | int | float | bool | None] = Field(default_factory=dict)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    conversation_id: str = Field(default_factory=lambda: str(uuid4()))
    intent: Intent | None = None
    context: ChatContext = Field(default_factory=ChatContext)
    requested_action: str | None = None
    authorization_context: dict[str, str] = Field(default_factory=dict)


class Evidence(BaseModel):
    source: str
    object_id: str
    summary: str
    visibility: Visibility = "public"
    tenant_id: str | None = None
    observed_at: str | None = None
    freshness: Freshness = "unknown"
    confidence: float = Field(ge=0, le=1)
    citation_uri: str | None = None
    jurisdiction: str | None = None
    sector: str | None = None
    source_type: str | None = None


class ChatResponse(BaseModel):
    answer: str
    intent: Intent
    conversation_id: str
    confidence: float = Field(ge=0, le=1)
    evidence: list[Evidence] = Field(default_factory=list)
    action_allowed: bool = False
    action_requires_approval: bool = False
    risk: Risk = "low"
    freshness: Freshness = "unknown"
    needs_clarification: bool = False
    clarification_question: str | None = None
    follow_up_questions: list[str] = Field(default_factory=list)
    access_tier: AccessTier = "public_general"
    language_requested: str | None = None
    language_detected: LanguageCode = "en"
    language_response: LanguageCode = "en"
    locale: str | None = None
    trace_id: str = Field(default_factory=lambda: str(uuid4()))
