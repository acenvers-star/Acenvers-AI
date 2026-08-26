from app.core.contracts import ChatRequest
from app.memory.state import ConversationState
from app.routing.query_router import build_query_plan


def test_deictic_query_resolves_to_previous_entities() -> None:
    state = ConversationState(scope="first_party", entities=("quantum",), language="id")
    plan = build_query_plan(
        ChatRequest(message="bagaimana dibandingkan dengan Trust?"),
        recent_turns=[{"role": "user", "content": "Jelaskan Acenvers Quantum"}],
        state=state,
    )
    assert plan.resolved_from_state is True
    assert "quantum" in plan.entities
    assert plan.needs_research is True


def test_explicit_entity_overrides_previous_state() -> None:
    state = ConversationState(scope="first_party", entities=("quantum",), language="id")
    plan = build_query_plan(
        ChatRequest(message="Bagaimana hubungan Trust dengan OJK?"),
        state=state,
    )
    assert plan.resolved_from_state is False
    assert "trust" in plan.entities
