from app.tools.policy import authorize, ToolDefinition


def test_high_risk_action_requires_approval():
    tool = ToolDefinition(
        name="security.rotate_credential",
        description="Rotate credential",
        operation="write",
        risk="high",
        required_scopes=["security:write"],
        requires_human_approval=True,
        audit_event="security.credential.rotate",
    )
    pending = authorize(tool, {"security:write"})
    assert pending.allowed is True
    assert pending.requires_approval is True
    approved = authorize(tool, {"security:write"}, approved=True)
    assert approved.allowed is True
    assert approved.requires_approval is False


def test_missing_scope_blocks_action():
    tool = ToolDefinition(
        name="production.change",
        description="Change production",
        operation="destructive",
        risk="critical",
        required_scopes=["production:write"],
        requires_human_approval=True,
        audit_event="production.change",
    )
    decision = authorize(tool, set(), approved=True)
    assert decision.allowed is False
