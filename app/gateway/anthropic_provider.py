"""Native Anthropic Messages API provider.

Until now Acenvers-AI's only non-stub path was `OpenAICompatibleProvider`
(one HTTP shape, one vendor family). This adds a second, independent
implementation of the same `ModelProvider` protocol used by `ModelRouter`,
following the same "build the system/user payload, call the API, extract
text" shape as `OpenAICompatibleProvider` so the two are easy to compare and
swap. This is what "model/provider independence" (a stated Acenvers-AI design
requirement) needs in practice: at least two real implementations behind one
interface, not just one implementation plus a deterministic fallback.
"""

from __future__ import annotations

import json
from typing import Any

import httpx

from app.agent.deliberation import build_deliberation
from app.core.contracts import ChatRequest
from app.security.redaction import redact


class ModelProviderUnavailable(RuntimeError):
    """Raised when the configured model provider cannot safely answer."""


_LANGUAGE_INSTRUCTIONS = {
    "en": "Answer in English.",
    "id": "Jawab dalam Bahasa Indonesia.",
    "ja": "日本語で回答してください。",
    "ko": "한국어로 답변하세요.",
    "zh": "请用中文回答。",
    "ar": "أجب باللغة العربية.",
    "es": "Responde en español.",
    "fr": "Répondez en français.",
}


class AnthropicProvider:
    def __init__(self, api_key: str, model: str, base_url: str = "https://api.anthropic.com", timeout: float = 45.0) -> None:
        if not api_key or not model:
            raise ValueError("AnthropicProvider requires api_key and model")
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    async def generate(self, request: ChatRequest, context: dict[str, Any]) -> str:
        mode = context.get("mode", "research")
        language = context.get("language", "en")
        model = context.get("model_name") or self.model
        deliberation = build_deliberation({**context, "message": request.message})
        language_instruction = _LANGUAGE_INSTRUCTIONS.get(language, _LANGUAGE_INSTRUCTIONS["en"])

        system = (
            "You are Acenvers-AI, the evidence-grounded intelligence layer for the Acenvers security platform. "
            "You must not answer beyond the evidence and context supplied in the user payload. "
            "You must not invent tool results, evidence, or claims about protected customer or internal data. "
            f"{language_instruction} Keep official organization names, product names, standard/regulation titles, "
            "identifiers and citations canonical/original regardless of response language."
        )

        user = redact({
            "message": request.message,
            "context": request.context.model_dump(),
            "mode": mode,
            "scope": context.get("scope"),
            "entities": context.get("entities", []),
            "task_type": context.get("task_type"),
            "actionability": context.get("actionability"),
            "language": language,
            "depth": context.get("depth", "comprehensive"),
            "response_style": context.get("response_style"),
            "problem_solving": context.get("problem_solving", False),
            "include_diagnosis": context.get("include_diagnosis", False),
            "include_action_plan": context.get("include_action_plan", False),
            "include_risk": context.get("include_risk", False),
            "tool_mode": context.get("tool_mode", "none"),
            "proposed_tools": context.get("proposed_tools", []),
            "investigation_loop": context.get("investigation_loop", False),
            "reasoning_iteration": context.get("reasoning_iteration", 1),
            "approval_required": context.get("approval_required", False),
            "requested_action": request.requested_action,
            "authorization_context": request.authorization_context,
            "deliberation": {
                "objective": deliberation.objective,
                "subproblems": deliberation.subproblems,
                "success_criteria": deliberation.success_criteria,
                "evidence_priorities": deliberation.evidence_priorities,
                "uncertainties": deliberation.uncertainties,
                "contradiction_checks": deliberation.contradiction_checks,
                "stop_conditions": deliberation.stop_conditions,
            },
            "recent_turns": context.get("recent_turns", []),
            "evidence": context.get("evidence", []),
            "acenvers_public_knowledge": context.get("acenvers", []),
            "structured": context.get("structured", {}),
            "graph": context.get("graph", []),
            "research": context.get("research", []),
            "methods": context.get("methods", []),
            "previous_verification_findings": context.get("previous_verification_findings", []),
            "loop_guidance": context.get("loop_guidance"),
        })

        payload = {
            "model": model,
            "max_tokens": 4096,
            "system": system,
            "messages": [
                {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
            ],
            "temperature": 0.35 if mode == "conversation" else 0.1,
        }
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(f"{self.base_url}/v1/messages", json=payload, headers=headers)
        except httpx.HTTPError as exc:
            raise ModelProviderUnavailable("Anthropic provider is unavailable") from exc
        if response.status_code >= 500:
            raise ModelProviderUnavailable("Anthropic provider returned a server error")
        response.raise_for_status()
        data = response.json()
        try:
            blocks = data["content"]
            text_blocks = [b["text"] for b in blocks if b.get("type") == "text"]
            if not text_blocks:
                raise KeyError("no text content block")
            return "\n".join(text_blocks)
        except (KeyError, IndexError, TypeError) as exc:
            raise ModelProviderUnavailable("Anthropic provider returned an invalid response") from exc
