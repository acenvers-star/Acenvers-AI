from typing import Any, Protocol

from app.core.contracts import ChatRequest
from app.core.settings import settings
from app.gateway.openai_compatible import OpenAICompatibleProvider
from app.gateway.provider_registry import ProviderRegistry, build_default_registry


class ModelProvider(Protocol):
    async def generate(self, request: ChatRequest, context: dict[str, Any]) -> str: ...


class DeterministicFoundationProvider:
    """Evidence-grounded fallback when no external model is configured."""

    @staticmethod
    def _first_party_answer(items: list[dict], language: str) -> str:
        if not items:
            return "Model provider belum dikonfigurasi dan first-party knowledge belum menemukan context yang cukup." if language == "id" else "The model provider is not configured and first-party knowledge did not provide enough context."
        lead = items[0]
        lines = [f"**{lead.get('title', 'Acenvers')}**", lead.get("summary", "")]
        rel = lead.get("relationships", [])
        if rel:
            lines.append(("\nHubungan utama: " if language == "id" else "\nKey relationships: ") + "; ".join(rel[:8]) + ".")
        if len(items) > 1:
            heading = "\nBagian terkait:" if language == "id" else "\nRelated areas:"
            lines.append(heading)
            for item in items[1:6]:
                line = f"- **{item.get('title')}** — {item.get('summary')}"
                if item.get("relationships"):
                    line += f" ({'; '.join(item['relationships'][:3])})"
                lines.append(line)
        return "\n".join(lines)

    async def generate(self, request: ChatRequest, context: dict[str, Any]) -> str:
        language = context.get("language", "en")
        scope = context.get("scope", "general")
        items = context.get("acenvers", [])
        if scope == "conversation":
            greetings = {
                "id": "Halo! Saya Acenvers-AI. Saya bisa ngobrol biasa, menjelaskan seluruh ekosistem Acenvers, atau membantu menganalisis masalah teknis, security, PQC, regulasi, dan arsitektur.",
                "en": "Hello! I’m Acenvers-AI. I can chat naturally, explain the Acenvers ecosystem, or help investigate technical, security, PQC, regulatory, and architecture problems.",
            }
            return greetings.get(language, greetings["en"])
        if scope in {"first_party", "mixed"}:
            return self._first_party_answer(items, language)
        task = context.get("task_type", "answer")
        if task in {"technical_troubleshooting", "security_finding", "problem_diagnosis", "action_request"}:
            return {
                "id": "Model provider belum dikonfigurasi. Saya bisa membantu menyusun diagnosis berbasis evidence yang tersedia, tetapi belum dapat melakukan reasoning generatif tingkat lanjut tanpa model provider.",
                "en": "The model provider is not configured. I can structure an evidence-based diagnosis, but advanced generative reasoning requires a configured model provider.",
            }.get(language, "The model provider is not configured for advanced reasoning.")
        return {
            "id": "Model provider belum dikonfigurasi. Saya tidak akan mengarang jawaban di luar evidence yang tersedia.",
            "en": "The model provider is not configured. I will not invent answers beyond the verified evidence available to Acenvers-AI.",
        }.get(language, "The model provider is not configured. I will not invent answers beyond verified evidence.")


class ModelRouter:
    def __init__(self, provider: ModelProvider | None = None, registry: ProviderRegistry | None = None) -> None:
        if provider is not None:
            self.provider = provider
        elif settings.model_provider == "openai_compatible" and settings.model_base_url and settings.model_api_key:
            self.provider = OpenAICompatibleProvider(base_url=settings.model_base_url, api_key=settings.model_api_key, model=settings.model_name)
        else:
            self.provider = DeterministicFoundationProvider()

        # Multi-provider path is additive and opt-in: it only activates when
        # one or more providers are actually configured via env vars (see
        # `build_default_registry`). Unconfigured deployments keep exactly
        # the single-provider behavior above, unchanged.
        self.registry = registry if registry is not None else build_default_registry()

    async def generate(self, request: ChatRequest, context: dict[str, Any]) -> str:
        enriched = dict(context)
        task = context.get("task_type", "answer")
        if settings.reasoning_model_name and task in {"technical_troubleshooting", "security_finding", "problem_diagnosis", "recommendation", "comparison", "action_request"}:
            enriched["model_name"] = settings.reasoning_model_name
        elif settings.fast_model_name and task in {"conversation", "answer"}:
            enriched["model_name"] = settings.fast_model_name

        if not self.registry.is_empty():
            try:
                return await self.registry.generate(request, enriched)
            except Exception:
                # Every registered provider failed (or raised unexpectedly).
                # Fall back to the single-slot provider/deterministic
                # foundation rather than surfacing an error to the user.
                pass
        return await self.provider.generate(request, enriched)
