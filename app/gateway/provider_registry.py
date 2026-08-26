"""Multi-provider catalog for Acenvers-AI's model gateway.

Before this, `ModelRouter` (see `app/gateway/router.py`) could only ever hold
one real provider slot: whatever `NUSEC_AI_MODEL_PROVIDER` pointed at, with a
deterministic fallback if unconfigured. That is a single point of failure and
the opposite of "model/provider independence" as a design requirement.

This registry lets Acenvers-AI configure *more than one* provider at once
(e.g. Anthropic as primary, an OpenAI-compatible endpoint as failover), pick
one by declared capability/task-type suitability, and fail over to the next
candidate if a provider raises. It is adapted from DeepCode's
`core/providers/catalog.py` + `registry.py` split (catalog = what's
configured and what it's good at; registry = runtime selection), simplified
down to Acenvers-AI's actual `ModelProvider` protocol.

This module only decides *which provider object* handles a request. It does
not change what goes into the request (redaction, evidence, deliberation) —
that stays owned by each provider implementation, same as before.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from app.core.contracts import ChatRequest
from app.core.settings import settings


class ModelProvider(Protocol):
    async def generate(self, request: ChatRequest, context: dict[str, Any]) -> str: ...


@dataclass(frozen=True)
class ProviderEntry:
    name: str
    provider: ModelProvider
    # Task types this provider is preferred for; empty tuple means "any".
    preferred_tasks: tuple[str, ...] = ()
    priority: int = 100  # lower runs first among equally-suited candidates


class AllProvidersUnavailable(RuntimeError):
    pass


class ProviderRegistry:
    def __init__(self) -> None:
        self._entries: list[ProviderEntry] = []

    def register(self, name: str, provider: ModelProvider, *, preferred_tasks: tuple[str, ...] = (), priority: int = 100) -> None:
        self._entries = [e for e in self._entries if e.name != name]
        self._entries.append(ProviderEntry(name=name, provider=provider, preferred_tasks=preferred_tasks, priority=priority))

    def is_empty(self) -> bool:
        return not self._entries

    def candidates(self, task_type: str) -> list[ProviderEntry]:
        matched = [e for e in self._entries if not e.preferred_tasks or task_type in e.preferred_tasks]
        unmatched = [e for e in self._entries if e not in matched]
        matched.sort(key=lambda e: e.priority)
        unmatched.sort(key=lambda e: e.priority)
        return matched + unmatched

    async def generate(self, request: ChatRequest, context: dict[str, Any]) -> str:
        task_type = str(context.get("task_type", "answer"))
        errors: list[str] = []
        for entry in self.candidates(task_type):
            try:
                return await entry.provider.generate(request, {**context, "provider_name": entry.name})
            except Exception as exc:  # noqa: BLE001 - deliberately broad: this is a failover boundary
                errors.append(f"{entry.name}: {exc}")
                continue
        raise AllProvidersUnavailable("; ".join(errors) or "no providers configured")


def build_default_registry() -> ProviderRegistry:
    """Build a registry from environment-configured providers.

    Providers are additive and optional: set only the env vars for the
    provider(s) you have credentials for. If nothing is configured, the
    registry is empty and `ModelRouter` falls back to its existing
    deterministic-foundation behavior (unchanged from before this module
    existed).
    """
    registry = ProviderRegistry()

    if settings.anthropic_api_key and settings.anthropic_model:
        from app.gateway.anthropic_provider import AnthropicProvider

        registry.register(
            "anthropic",
            AnthropicProvider(
                api_key=settings.anthropic_api_key,
                model=settings.anthropic_model,
                base_url=settings.anthropic_base_url or "https://api.anthropic.com",
            ),
            preferred_tasks=("technical_troubleshooting", "security_finding", "problem_diagnosis", "recommendation", "comparison", "action_request"),
            priority=10,
        )

    if settings.model_provider == "openai_compatible" and settings.model_base_url and settings.model_api_key:
        from app.gateway.openai_compatible import OpenAICompatibleProvider

        registry.register(
            "openai_compatible",
            OpenAICompatibleProvider(base_url=settings.model_base_url, api_key=settings.model_api_key, model=settings.model_name),
            priority=20,
        )

    return registry
