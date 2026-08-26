from app.core.contracts import ChatRequest
from app.orchestration.response_planner import build_response_plan
from app.routing.query_router import build_query_plan


def test_troubleshooting_plan_becomes_investigation_with_action_plan():
    request = ChatRequest(message="Bug login 500 setelah deploy, bagaimana perbaikannya?")
    plan = build_query_plan(request)
    response_plan = build_response_plan(request, plan, [], evidence_count=2)
    assert response_plan.problem_solving is True
    assert response_plan.include_diagnosis is True
    assert response_plan.include_action_plan is True
    assert response_plan.answer_style == "investigation"
    assert response_plan.tool_mode == "investigate"
    assert response_plan.investigation_loop is True
    assert response_plan.max_iterations == 3
    assert "inspect_ci" in response_plan.proposed_tools


def test_security_finding_plan_includes_risk():
    request = ChatRequest(message="Temuan SSRF pada endpoint API, apa risiko dan fix-nya?")
    plan = build_query_plan(request)
    response_plan = build_response_plan(request, plan, [], evidence_count=1)
    assert plan.task_type == "security_finding"
    assert response_plan.include_risk is True
    assert response_plan.include_action_plan is True
    assert response_plan.tool_mode == "security_audit"
    assert "correlate_finding" in response_plan.proposed_tools


def test_action_request_requires_approval_before_execution():
    request = ChatRequest(message="Perbaiki bug dan deploy ke production")
    plan = build_query_plan(request)
    response_plan = build_response_plan(request, plan, [], evidence_count=1)
    assert plan.task_type == "action_request"
    assert response_plan.tool_mode == "plan_then_act"
    assert response_plan.approval_required is True
    assert response_plan.investigation_loop is True
