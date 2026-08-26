from app.agent.tool_catalog import TOOLS, available_tools, get_tool


def test_catalog_declares_read_only_inspection_tools():
    assert get_tool("inspect_repository") is not None
    assert get_tool("inspect_repository").read_only is True
    assert get_tool("inspect_code").requires_authorization is True
    assert get_tool("verify_claims") is not None
    assert get_tool("verify_claims").requires_authorization is False


def test_unavailable_tools_are_not_claimed_as_executable():
    assert available_tools(("inspect_repository", "inspect_code", "verify_change")) == ()


def test_every_proposed_tool_has_a_catalog_entry():
    from app.orchestration.response_planner import build_response_plan
    from app.core.contracts import ChatRequest
    from app.routing.query_router import build_query_plan

    request = ChatRequest(message="Bug login 500 setelah deploy, bagaimana perbaikannya?")
    plan = build_query_plan(request)
    response_plan = build_response_plan(request, plan, [], evidence_count=1)
    assert all(name in TOOLS for name in response_plan.proposed_tools)
