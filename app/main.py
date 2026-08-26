from pathlib import Path

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.context.engine import ContextEngine
from app.core.contracts import ChatRequest, ChatResponse
from app.core.settings import settings
from app.gateway.core_client import CoreClient, CoreUnavailable
from app.gateway.router import ModelRouter
from app.orchestration.engine import Orchestrator
from app.public_research.policy import (
    CUSTOMER_AUTHORIZED,
    INTERNAL_AUTHORIZED,
    PUBLIC_GENERAL,
    classify_access_tier,
    is_public_request,
    validate_public_request,
)
from app.retrieval.core_http import CoreHttpRetriever
from app.retrieval.core_graph import CoreGraphRetriever
from app.retrieval.methods_catalog import MethodsCatalogRetriever
from app.retrieval.acenvers_catalog import AcenversCatalogRetriever
from app.retrieval.research_catalog import ResearchCatalogRetriever


app = FastAPI(title="Acenvers-AI", version="0.5.0")
web_dir = Path(__file__).parent / "web"

origins = [x.strip() for x in settings.cors_allowed_origins_csv.split(",") if x.strip()]
if origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "X-Acenvers-Core-Delegation"],
    )

core_client = None
core = None
graph = None
if settings.core_base_url and settings.core_auth_mode in {"service_internal", "delegated"}:
    core_client = CoreClient(
        settings.core_base_url,
        settings.core_access_token if settings.core_auth_mode == "service_internal" else None,
    )
    core = CoreHttpRetriever(core_client)
    graph = CoreGraphRetriever(core_client)

research = ResearchCatalogRetriever()
methods = MethodsCatalogRetriever()
acenvers = AcenversCatalogRetriever()
context_engine = ContextEngine(core=core, graph=graph, research=research, methods=methods, acenvers=acenvers)
router = ModelRouter()
orchestrator = Orchestrator(router=router, context=context_engine)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "acenvers-ai", "version": "0.5.0"}


@app.get("/assistant")
async def assistant() -> FileResponse:
    return FileResponse(web_dir / "assistant.html")


@app.get("/assistant.css")
async def assistant_css() -> FileResponse:
    return FileResponse(web_dir / "assistant.css", media_type="text/css")


@app.get("/assistant.js")
async def assistant_js() -> FileResponse:
    return FileResponse(web_dir / "assistant.js", media_type="text/javascript")


@app.get("/assistant/config")
async def assistant_config() -> dict[str, object]:
    return {
        "core_delegation_url": (settings.core_public_base_url.rstrip("/") + "/api/v1/auth/ai/delegation") if settings.core_public_base_url else None,
        "ai_read_scopes": ["accounts:read", "risk:read", "compliance:read", "crypto:read", "audit:read", "scans:read"],
        "public_research": True,
        "capabilities": ["ask", "investigate", "explain", "recommend"],
        "access_tiers": [PUBLIC_GENERAL, "public_specific", CUSTOMER_AUTHORIZED, INTERNAL_AUTHORIZED],
        "visibility_lattice": {
            "public_general": ["public"],
            "public_specific": ["public"],
            "customer_authorized": ["public", "customer"],
            "internal_authorized": ["public", "customer", "internal"],
        },
    }


async def _bind_delegated_identity(request: ChatRequest, token: str) -> ChatRequest:
    if core_client is None:
        raise HTTPException(status_code=503, detail="Acenvers-Core delegated authorization is unavailable")
    try:
        identity = await core_client.get("/api/v1/auth/ai/introspect", delegated_token=token)
    except (CoreUnavailable, PermissionError):
        raise HTTPException(status_code=401, detail="Acenvers-Core delegated identity is invalid or unavailable")
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Acenvers-Core delegated identity is invalid") from exc

    principal_tenant = str(identity.get("tenant_id") or "")
    principal_type = str(identity.get("user_type") or "")
    principal_scopes = {str(x) for x in identity.get("scopes", [])}
    requested_mode = request.context.mode
    requested_tenant = request.context.tenant_id

    if requested_mode == "customer":
        if principal_type == "INTERNAL":
            raise HTTPException(status_code=403, detail="internal identity cannot be downgraded to customer context")
        if not principal_tenant or requested_tenant != principal_tenant:
            raise HTTPException(status_code=403, detail="customer tenant context does not match Core delegated identity")
    elif requested_mode == "internal":
        if principal_type != "INTERNAL":
            raise HTTPException(status_code=403, detail="internal context requires an INTERNAL delegated identity")
        if requested_tenant and requested_tenant != principal_tenant:
            raise HTTPException(status_code=403, detail="internal tenant context does not match Core delegated identity")
        requested_tenant = principal_tenant
    else:
        raise HTTPException(status_code=401, detail="private context requires explicit customer or internal mode")

    if not principal_scopes:
        raise HTTPException(status_code=403, detail="delegated identity has no active scopes")

    return request.model_copy(
        update={
            "authorization_context": {
                "core_delegation": token,
                "principal": str(identity.get("principal") or ""),
                "tenant_id": principal_tenant,
                "user_type": principal_type,
            },
            "context": request.context.model_copy(update={
                "tenant_id": requested_tenant,
                "mode": requested_mode,
            }),
        }
    )


@app.post("/v1/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, x_core_delegation: str | None = Header(default=None, alias="X-Acenvers-Core-Delegation")) -> ChatResponse:
    public_mode = is_public_request(request)

    if public_mode:
        try:
            validate_public_request(request)
            access_tier = classify_access_tier(request)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        request = request.model_copy(
            update={
                "authorization_context": {},
                "context": request.context.model_copy(
                    update={"tenant_id": None, "mode": "public", "access_tier": access_tier}
                ),
            }
        )
    else:
        if settings.require_delegation_for_chat and settings.core_auth_mode == "delegated" and not x_core_delegation:
            raise HTTPException(status_code=401, detail="Acenvers-Core delegated identity diperlukan")
        if not x_core_delegation:
            raise HTTPException(status_code=401, detail="Acenvers-Core delegated identity diperlukan")

        request = await _bind_delegated_identity(request, x_core_delegation)
        try:
            access_tier = classify_access_tier(request)
        except ValueError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        request = request.model_copy(
            update={"context": request.context.model_copy(update={"access_tier": access_tier})}
        )

    return await orchestrator.respond(request)
