from app.core.contracts import ChatRequest, Evidence
from app.routing.query_router import build_query_plan
from app.verification.answer_verifier import AnswerVerifier


def test_research_without_evidence_is_blocked() -> None:
    request = ChatRequest(message="Apa itu NIST?")
    plan = build_query_plan(request, [])
    result = AnswerVerifier().verify(request, plan, "NIST adalah framework...", [])
    assert not result.accepted
    assert any(f.code == "NO_EVIDENCE" for f in result.findings)


def test_first_party_answer_requires_target_entity() -> None:
    request = ChatRequest(message="Apa itu Acenvers Trust?")
    plan = build_query_plan(request, [])
    evidence = [Evidence(source="Acenvers", object_id="acenvers-trust", summary="Acenvers Trust", confidence=0.98, freshness="fresh", source_type="acenvers_first_party")]
    result = AnswerVerifier().verify(request, plan, "Acenvers adalah platform keamanan.", evidence)
    assert any(f.code == "ENTITY_DROPPED" for f in result.findings)


def test_grounded_answer_is_accepted() -> None:
    request = ChatRequest(message="Apa itu Acenvers Trust?")
    plan = build_query_plan(request, [])
    evidence = [Evidence(source="Acenvers", object_id="acenvers-trust", summary="Acenvers Trust", confidence=0.98, freshness="fresh", source_type="acenvers_first_party")]
    result = AnswerVerifier().verify(request, plan, "Acenvers Trust adalah capability Acenvers untuk regulatory intelligence, compliance readiness, evidence dan audit.", evidence)
    assert result.accepted


def test_problem_answer_requires_investigation_structure() -> None:
    request = ChatRequest(message="Bug login 500 setelah deploy, bagaimana perbaikannya?")
    plan = build_query_plan(request, [])
    evidence = [Evidence(source="CI", object_id="run-500", summary="HTTP 500 after deployment", confidence=0.95, freshness="fresh", source_type="ci")]
    weak = AnswerVerifier().verify(request, plan, "Kemungkinan ada masalah konfigurasi.", evidence)
    assert any(f.code == "WEAK_INVESTIGATION" for f in weak.findings)


def test_action_completion_requires_authorization() -> None:
    request = ChatRequest(message="Perbaiki dan deploy bug ini")
    plan = build_query_plan(request, [])
    evidence = [Evidence(source="CI", object_id="run-500", summary="HTTP 500", confidence=0.95, freshness="fresh", source_type="ci")]
    result = AnswerVerifier().verify(request, plan, "Bug sudah diperbaiki dan successfully deployed.", evidence)
    assert not result.accepted
    assert any(f.code == "UNAUTHORIZED_COMPLETION_CLAIM" for f in result.findings)
