from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


CoreAuthMode = Literal["disabled", "service_internal", "delegated"]


class Settings(BaseSettings):
    model_provider: str = "stub"
    model_name: str = "acenvers-reasoner"
    reasoning_model_name: str = ""
    fast_model_name: str = ""
    model_base_url: str = ""
    model_api_key: str = ""
    anthropic_api_key: str = ""
    anthropic_model: str = ""
    anthropic_base_url: str = ""
    core_base_url: str = ""
    core_public_base_url: str = ""
    core_access_token: str = ""
    core_auth_mode: CoreAuthMode = "disabled"
    require_delegation_for_chat: bool = True
    cors_allowed_origins_csv: str = ""
    research_mode: str = "approved_sources_only"
    research_fetch_enabled: bool = True
    research_fetch_timeout_seconds: float = 10.0
    research_max_sources_per_query: int = 5
    research_max_chars_per_source: int = 12000
    memory_max_turns: int = 12
    memory_max_chars_per_turn: int = 4000
    trace_max_items: int = 2048
    context_token_budget: int = 24000
    require_evidence: bool = True
    require_approval_for_high_risk_actions: bool = True
    environment: str = "development"

    model_config = SettingsConfigDict(env_prefix="NUSEC_AI_", extra="ignore")

    def validate_runtime(self) -> None:
        production = self.environment.lower() == "production"
        if self.research_mode != "approved_sources_only":
            raise RuntimeError("NUSEC_AI_RESEARCH_MODE must remain approved_sources_only")
        if self.research_max_sources_per_query < 1 or self.research_max_sources_per_query > 20:
            raise RuntimeError("NUSEC_AI_RESEARCH_MAX_SOURCES_PER_QUERY must be 1..20")
        if self.research_max_chars_per_source < 1000 or self.research_max_chars_per_source > 50000:
            raise RuntimeError("NUSEC_AI_RESEARCH_MAX_CHARS_PER_SOURCE must be 1000..50000")
        if self.memory_max_turns < 1 or self.memory_max_turns > 100:
            raise RuntimeError("NUSEC_AI_MEMORY_MAX_TURNS must be 1..100")
        if self.trace_max_items < 100 or self.trace_max_items > 10000:
            raise RuntimeError("NUSEC_AI_TRACE_MAX_ITEMS must be 100..10000")
        if production:
            if self.model_provider.lower() in {"stub", "mock", "test"}:
                raise RuntimeError("NUSEC_AI_MODEL_PROVIDER cannot be stub/mock/test in production")
            if not self.model_base_url:
                raise RuntimeError("NUSEC_AI_MODEL_BASE_URL is required in production")
            if not self.model_api_key:
                raise RuntimeError("NUSEC_AI_MODEL_API_KEY is required in production")
            if self.core_auth_mode != "delegated" or not self.require_delegation_for_chat:
                raise RuntimeError("production AI chat requires delegated Core authorization")
            if not self.core_base_url or not self.core_public_base_url:
                raise RuntimeError("production AI requires Core base URLs")
            origins = {x.strip().rstrip("/").lower() for x in self.cors_allowed_origins_csv.split(",") if x.strip()}
            required_origins = {
                "https://acenvers.com",
                "https://acenvers.netlify.app",
                "https://customer-acenvers.netlify.app",
                "https://internal-acenvers.netlify.app",
            }
            if not required_origins.issubset(origins):
                raise RuntimeError("production AI CORS must include the active Acenvers public, customer, and internal origins")
            if not self.require_evidence:
                raise RuntimeError("production AI must require evidence")
            if not self.require_approval_for_high_risk_actions:
                raise RuntimeError("production AI must require approval for high-risk actions")
            if self.research_fetch_timeout_seconds <= 0 or self.research_fetch_timeout_seconds > 30:
                raise RuntimeError("NUSEC_AI_RESEARCH_FETCH_TIMEOUT_SECONDS must be >0 and <=30")


settings = Settings()
settings.validate_runtime()
