from app.core.contracts import ChatRequest
from app.orchestration.response_planner import build_response_plan
from app.routing.query_router import build_query_plan


def test_ambiguous_deictic_question_without_history_requests_clarification() -> None:
    request = ChatRequest(message="Bagaimana dengan itu?")
    plan = build_query_plan(request, [])
    response_plan = build_response_plan(request, plan, [], evidence_count=0)
    assert response_plan.needs_clarification is True
    assert response_plan.clarification_question


def test_first_party_question_gets_contextual_followups() -> None:
    request = ChatRequest(message="Jelaskan Acenvers-AI")
    plan = build_query_plan(request, [])
    response_plan = build_response_plan(request, plan, [], evidence_count=4)
    assert response_plan.needs_clarification is False
    assert any("Core" in item for item in response_plan.follow_up_questions)


def test_casual_conversation_stays_natural() -> None:
    request = ChatRequest(message="Halo")
    plan = build_query_plan(request, [])
    response_plan = build_response_plan(request, plan, [], evidence_count=0)
    assert response_plan.answer_style == "natural_conversation"
    assert response_plan.answer_depth == "brief"
