import pytest

from app.core.contracts import ChatRequest, ChatContext, Evidence
from app.public_research.policy import (
    CUSTOMER_AUTHORIZED,
    INTERNAL_AUTHORIZED,
    PUBLIC_GENERAL,
    PUBLIC_SPECIFIC,
    can_access_evidence,
    classify_access_tier,
)


def test_public_general_sees_public_only():
    request = ChatRequest(message="Halo")
    assert classify_access_tier(request) == PUBLIC_GENERAL
    assert can_access_evidence(access_tier=PUBLIC_GENERAL, evidence_visibility="public", evidence_tenant_id=None, request_tenant_id=None)
    assert not can_access_evidence(access_tier=PUBLIC_GENERAL, evidence_visibility="customer", evidence_tenant_id="tenant-a", request_tenant_id=None)
    assert not can_access_evidence(access_tier=PUBLIC_GENERAL, evidence_visibility="internal", evidence_tenant_id=None, request_tenant_id=None)


def test_public_specific_is_still_public_only():
    request = ChatRequest(message="Jelaskan detail arsitektur Acenvers", intent="public_research")
    assert classify_access_tier(request) == PUBLIC_SPECIFIC
    assert can_access_evidence(access_tier=PUBLIC_SPECIFIC, evidence_visibility="public", evidence_tenant_id=None, request_tenant_id=None)
    assert not can_access_evidence(access_tier=PUBLIC_SPECIFIC, evidence_visibility="customer", evidence_tenant_id="tenant-a", request_tenant_id=None)


def test_customer_sees_public_and_own_tenant_only():
    request = ChatRequest(
        message="Bagaimana posture saya?",
        context=ChatContext(mode="customer", tenant_id="tenant-a"),
        authorization_context={"core_delegation": "delegated"},
    )
    assert classify_access_tier(request) == CUSTOMER_AUTHORIZED
    assert can_access_evidence(access_tier=CUSTOMER_AUTHORIZED, evidence_visibility="public", evidence_tenant_id=None, request_tenant_id="tenant-a")
    assert can_access_evidence(access_tier=CUSTOMER_AUTHORIZED, evidence_visibility="customer", evidence_tenant_id="tenant-a", request_tenant_id="tenant-a")
    assert not can_access_evidence(access_tier=CUSTOMER_AUTHORIZED, evidence_visibility="customer", evidence_tenant_id="tenant-b", request_tenant_id="tenant-a")
    assert not can_access_evidence(access_tier=CUSTOMER_AUTHORIZED, evidence_visibility="internal", evidence_tenant_id=None, request_tenant_id="tenant-a")


def test_internal_sees_public_customer_and_internal():
    request = ChatRequest(
        message="Audit internal system",
        context=ChatContext(mode="internal"),
        authorization_context={"core_delegation": "internal"},
    )
    assert classify_access_tier(request) == INTERNAL_AUTHORIZED
    for visibility, tenant in (("public", None), ("customer", "tenant-a"), ("internal", None)):
        assert can_access_evidence(access_tier=INTERNAL_AUTHORIZED, evidence_visibility=visibility, evidence_tenant_id=tenant, request_tenant_id=None)


def test_customer_requires_tenant_and_authorization():
    with pytest.raises(ValueError):
        classify_access_tier(ChatRequest(message="private", context=ChatContext(mode="customer")))


def test_internal_requires_authorization():
    with pytest.raises(ValueError):
        classify_access_tier(ChatRequest(message="internal", context=ChatContext(mode="internal")))
