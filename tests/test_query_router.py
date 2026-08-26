from app.core.contracts import ChatRequest, ChatContext
from app.routing.query_router import build_query_plan


def test_first_party_product_query() -> None:
    plan = build_query_plan(ChatRequest(message="Jelaskan seluruh produk dan layanan Acenvers"))
    assert plan.scope == "first_party"
    assert plan.needs_core is False
    assert "services" in plan.entities


def test_architecture_query_uses_first_party_context() -> None:
    plan = build_query_plan(ChatRequest(message="Bagaimana hubungan Acenvers AI dengan Core dan NusaTes?"))
    assert plan.scope == "first_party"
    assert {"ai", "core", "nusatest"}.issubset(set(plan.entities))


def test_mixed_product_and_regulatory_query() -> None:
    plan = build_query_plan(ChatRequest(message="Bagaimana Acenvers Trust membantu OJK compliance?"))
    assert plan.scope == "mixed"
    assert plan.needs_research is True
    assert "trust" in plan.entities


def test_private_request_from_public_context_is_not_exposed() -> None:
    plan = build_query_plan(ChatRequest(message="Berapa security score saya?", context=ChatContext(mode="public_research")))
    assert plan.scope == "private_core_requested"
    assert plan.needs_core is True


def test_private_internal_context_is_core_scoped() -> None:
    plan = build_query_plan(ChatRequest(message="Show my critical findings", context=ChatContext(mode="internal")))
    assert plan.scope == "private_core"
    assert plan.needs_core is True
