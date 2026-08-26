from app.core.contracts import ChatRequest
from app.routing.query_router import build_query_plan


def req(message: str) -> ChatRequest:
    return ChatRequest(message=message)


def test_routes_technical_website_bug_as_actionable():
    plan = build_query_plan(req("Widget AI di Chrome muncul di kiri atas dan kemudian hilang"))
    assert plan.task_type == "technical_troubleshooting"
    assert plan.actionability == "actionable"


def test_routes_security_finding():
    plan = build_query_plan(req("Temukan vulnerability XSS pada kode website saya"))
    assert plan.task_type == "security_finding"
    assert plan.actionability == "actionable"


def test_routes_comparison_as_decision_support():
    plan = build_query_plan(req("Bandingkan NIST CSF dengan ISO 27001 untuk perusahaan saya"))
    assert plan.task_type == "comparison"
    assert plan.actionability == "decision_support"


def test_routes_recommendation_as_decision_support():
    plan = build_query_plan(req("Apa rekomendasi terbaik untuk memperbaiki arsitektur ini?"))
    assert plan.task_type == "recommendation"
    assert plan.actionability == "decision_support"


def test_routes_action_request_as_actionable():
    plan = build_query_plan(req("Perbaiki bug login dan buatkan langkah deploy yang aman"))
    assert plan.task_type == "action_request"
    assert plan.actionability == "actionable"


def test_routes_incident_response():
    plan = build_query_plan(req("Ada insiden breach pada API setelah deployment, buat incident response plan"))
    assert plan.task_type == "incident_response"
    assert plan.actionability == "actionable"


def test_routes_architecture():
    plan = build_query_plan(req("Rancang arsitektur Acenvers-Core dan Acenvers AI untuk customer console"))
    assert plan.task_type == "architecture"
    assert plan.actionability == "decision_support"


def test_routes_integration():
    plan = build_query_plan(req("Bagaimana integrasi Acenvers-Core dengan Acenvers AI?"))
    assert plan.task_type == "integration"
    assert plan.actionability == "actionable"


def test_routes_implementation():
    plan = build_query_plan(req("Buat rencana implementasi Acenvers Secure di AWS"))
    assert plan.task_type == "implementation"
    assert plan.actionability == "actionable"


def test_routes_migration():
    plan = build_query_plan(req("Buat rencana migrasi dari sistem lama ke Acenvers-Core tanpa downtime"))
    assert plan.task_type == "migration"
    assert plan.actionability == "actionable"
