from app.tools.policy import ToolDefinition, authorize


def test_missing_scope_denies_tool() -> None:
    tool = ToolDefinition(
        name='read_findings',
        description='Read security findings',
        operation='read',
        risk='low',
        required_scopes=['security:read'],
        audit_event='ai.tool.read_findings',
    )
    decision = authorize(tool, scopes=set())
    assert decision.allowed is False


def test_high_risk_tool_requires_approval() -> None:
    tool = ToolDefinition(
        name='rotate_credential',
        description='Rotate a production credential',
        operation='destructive',
        risk='critical',
        required_scopes=['security:write'],
        requires_human_approval=True,
        audit_event='ai.tool.rotate_credential',
    )
    decision = authorize(tool, scopes={'security:write'})
    assert decision.allowed is True
    assert decision.requires_approval is True
