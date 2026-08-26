from app.core.contracts import ChatRequest, AccessTier, Visibility


PUBLIC_GENERAL = "public_general"
PUBLIC_SPECIFIC = "public_specific"
PUBLIC_RESEARCH_MODE = "public_research"
CUSTOMER_AUTHORIZED = "customer_authorized"
INTERNAL_AUTHORIZED = "internal_authorized"


def is_public_request(request: ChatRequest) -> bool:
    return (
        request.context.mode in {None, "public", PUBLIC_RESEARCH_MODE}
        and not request.context.tenant_id
        and not request.authorization_context
    )


def is_public_research(request: ChatRequest) -> bool:
    return request.context.mode == PUBLIC_RESEARCH_MODE or request.intent == "public_research"


def classify_access_tier(request: ChatRequest, *, first_party: bool = False, research: bool = False) -> AccessTier:
    """Return the effective access tier without treating specificity as privacy.

    Public questions may be highly specific when their answer uses only
    approved public/company knowledge. Customer access is limited to the
    authenticated customer's own tenant; internal access is the highest
    authorized tier and may see public, customer, and internal evidence.
    """
    if request.context.mode == "internal":
        if not request.authorization_context:
            raise ValueError("internal access requires authorization context")
        return INTERNAL_AUTHORIZED
    if request.context.mode == "customer":
        if not request.authorization_context or not request.context.tenant_id:
            raise ValueError("customer access requires authorization context and tenant identity")
        return CUSTOMER_AUTHORIZED
    if request.context.tenant_id or request.authorization_context:
        raise ValueError("private identity cannot be used with public access")
    return PUBLIC_SPECIFIC if (is_public_research(request) or first_party or research) else PUBLIC_GENERAL


def allowed_visibility(access_tier: AccessTier) -> frozenset[Visibility]:
    if access_tier in {PUBLIC_GENERAL, PUBLIC_SPECIFIC}:
        return frozenset({"public"})
    if access_tier == CUSTOMER_AUTHORIZED:
        return frozenset({"public", "customer"})
    return frozenset({"public", "customer", "internal"})


def can_access_evidence(*, access_tier: AccessTier, evidence_visibility: Visibility, evidence_tenant_id: str | None, request_tenant_id: str | None) -> bool:
    if evidence_visibility == "public":
        return True
    if access_tier == CUSTOMER_AUTHORIZED:
        return evidence_visibility == "customer" and bool(request_tenant_id) and evidence_tenant_id == request_tenant_id
    if access_tier == INTERNAL_AUTHORIZED:
        if evidence_visibility == "customer":
            return True
        return evidence_visibility == "internal"
    return False


def validate_public_request(request: ChatRequest) -> None:
    if not is_public_request(request):
        raise ValueError("request is not public-safe context")
    if request.context.tenant_id:
        raise ValueError("public context cannot carry tenant identity")
    if request.authorization_context:
        raise ValueError("public context cannot carry private authorization context")
    if request.context.mode in {"customer", "internal"}:
        raise ValueError("authorized mode cannot be used without authorization")
