import pytest

from app.core.contracts import ChatRequest, Evidence
from app.public_research.policy import can_access_evidence, classify_access_tier


def test_public_specific_never_receives_protected_evidence() -> None:
    request = ChatRequest(message="Jelaskan detail Acenvers-Core", context={})
    assert classify_access_tier(request, first_party=True) == "public_specific"
    assert can_access_evidence(
        access_tier="public_specific",
        evidence_visibility="public",
        evidence_tenant_id=None,
        request_tenant_id=None,
    ) is True
    assert can_access_evidence(
        access_tier="public_specific",
        evidence_visibility="customer",
        evidence_tenant_id="t1",
        request_tenant_id=None,
    ) is False
    assert can_access_evidence(
        access_tier="public_specific",
        evidence_visibility="internal",
        evidence_tenant_id=None,
        request_tenant_id=None,
    ) is False


def test_customer_is_tenant_scoped() -> None:
    request = ChatRequest(message="Show my posture", context={"mode": "customer", "tenant_id": "t1"}, authorization_context={"core_delegation": "delegated"})
    assert classify_access_tier(request) == "customer_authorized"
    assert can_access_evidence(access_tier="customer_authorized", evidence_visibility="customer", evidence_tenant_id="t1", request_tenant_id="t1") is True
    assert can_access_evidence(access_tier="customer_authorized", evidence_visibility="customer", evidence_tenant_id="t2", request_tenant_id="t1") is False
    assert can_access_evidence(access_tier="customer_authorized", evidence_visibility="internal", evidence_tenant_id=None, request_tenant_id="t1") is False


def test_internal_can_see_public_customer_and_internal() -> None:
    request = ChatRequest(message="Show the company view", context={"mode": "internal"}, authorization_context={"core_delegation": "internal"})
    assert classify_access_tier(request) == "internal_authorized"
    for visibility, tenant in (("public", None), ("customer", "t2"), ("internal", None)):
        assert can_access_evidence(access_tier="internal_authorized", evidence_visibility=visibility, evidence_tenant_id=tenant, request_tenant_id=None) is True


def test_customer_requires_tenant_and_authorization() -> None:
    with pytest.raises(ValueError):
        classify_access_tier(ChatRequest(message="show customer data", context={"mode": "customer", "tenant_id": "t1"}))
    with pytest.raises(ValueError):
        classify_access_tier(ChatRequest(message="show customer data", context={"mode": "customer"}, authorization_context={"core_delegation": "x"}))


def test_public_cannot_carry_private_identity() -> None:
    with pytest.raises(ValueError):
        classify_access_tier(ChatRequest(message="public question", context={"tenant_id": "t1"}))
