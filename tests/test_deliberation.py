from app.agent.deliberation import build_deliberation


def test_technical_deliberation_prioritizes_root_cause_and_verification() -> None:
    plan = build_deliberation({
        "message": "Widget AI tidak muncul setelah refresh",
        "task_type": "technical_troubleshooting",
        "scope": "first_party",
        "entities": ["ai"],
        "evidence": [],
    })
    assert "root-cause" in plan.subproblems[1]
    assert any("verification" in item.lower() for item in plan.success_criteria)
    assert plan.uncertainties


def test_security_deliberation_checks_attack_path_and_residual_risk() -> None:
    plan = build_deliberation({
        "message": "Temuan SSRF pada API",
        "task_type": "security_finding",
        "scope": "private_core",
        "entities": ["core"],
        "evidence": [{"object_id": "finding-1"}],
    })
    joined = " ".join(plan.subproblems).lower()
    assert "attack path" in joined
    assert "residual risk" in joined


def test_research_deliberation_scopes_jurisdiction_and_conflicts() -> None:
    plan = build_deliberation({
        "message": "Bandingkan regulasi AI untuk Indonesia",
        "task_type": "research",
        "scope": "research",
        "entities": [],
        "evidence": [],
    })
    assert any("jurisdiction" in item.lower() for item in plan.subproblems)
    assert any("conflict" in item.lower() for item in plan.subproblems)
