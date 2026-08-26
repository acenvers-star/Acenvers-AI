import asyncio
from typing import Any

from app.core.contracts import AccessTier, ChatRequest, Evidence
from app.gateway.core_client import CoreClient, CoreUnavailable
from app.public_research.policy import classify_access_tier


class CoreGraphRetriever:
    """Builds graph-like security context from authorized Core read APIs."""

    READ_PATHS = (
        "/api/v1/product/summary",
        "/api/v1/product/top-risks",
        "/api/v1/product/attack-paths",
        "/api/v1/product/identities",
        "/api/v1/product/assets",
    )

    def __init__(self, client: CoreClient) -> None:
        self.client = client

    async def _get(self, path: str, delegated_token: str | None) -> tuple[str, Any | None]:
        try:
            return path, await self.client.get(path, delegated_token=delegated_token)
        except (CoreUnavailable, PermissionError):
            return path, None

    async def retrieve(self, request: ChatRequest) -> tuple[list[dict], list[Evidence]]:
        tier: AccessTier = request.context.access_tier or classify_access_tier(request)
        if tier not in {"customer_authorized", "internal_authorized"}:
            return [], []
        delegated_token = request.authorization_context.get("core_delegation")
        if not delegated_token and not self.client.service_token:
            return [], []
        results = await asyncio.gather(*(self._get(path, delegated_token) for path in self.READ_PATHS))
        graph: list[dict] = []
        evidence: list[Evidence] = []
        visibility = "internal" if tier == "internal_authorized" else "customer"
        tenant_id = None if tier == "internal_authorized" else request.context.tenant_id
        for path, payload in results:
            if payload is None:
                continue
            object_type = path.rsplit("/", 1)[-1]
            graph.append({"type": object_type, "source": "Acenvers-Core", "path": path, "data": payload})
            evidence.append(
                Evidence(
                    source="Acenvers-Core",
                    object_id=f"graph:{object_type}",
                    summary=f"Security graph context from {path}",
                    visibility=visibility,
                    tenant_id=tenant_id,
                    freshness="fresh",
                    confidence=1.0,
                )
            )
        return graph, evidence
