from typing import Any

from app.core.contracts import AccessTier, ChatRequest, Evidence
from app.gateway.core_client import CoreClient, CoreUnavailable
from app.public_research.policy import classify_access_tier


class CoreHttpRetriever:
    def __init__(self, client: CoreClient) -> None:
        self.client = client

    async def retrieve(self, request: ChatRequest) -> tuple[dict[str, Any], list[Evidence]]:
        tier: AccessTier = request.context.access_tier or classify_access_tier(request)
        workspace = (request.context.workspace or "customer").strip().lower()

        if tier == "internal_authorized":
            allowed = {
                "internal": "/api/v1/internal-experience/command-center",
                "commercial": "/api/v1/commercial/menu",
                "security": "/api/v1/product/summary",
                "customer": "/api/v1/product/summary",
            }
        elif tier == "customer_authorized":
            allowed = {
                "security": "/api/v1/product/summary",
                "customer": "/api/v1/product/summary",
            }
        else:
            return {}, []

        path = allowed.get(workspace, allowed["customer"])
        delegated_token = request.authorization_context.get("core_delegation")
        if not delegated_token and not self.client.service_token:
            return {}, []
        try:
            data = await self.client.get(path, delegated_token=delegated_token)
        except (CoreUnavailable, PermissionError):
            return {}, []

        visibility = "internal" if tier == "internal_authorized" else "customer"
        evidence = [
            Evidence(
                source="Acenvers-Core",
                object_id=request.context.object_id or workspace,
                summary=f"Authoritative Core response from {path}",
                visibility=visibility,
                tenant_id=None if tier == "internal_authorized" else request.context.tenant_id,
                freshness="fresh",
                confidence=1.0,
            )
        ]
        return data if isinstance(data, dict) else {"data": data}, evidence
