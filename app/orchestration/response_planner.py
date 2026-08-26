from __future__ import annotations

from dataclasses import dataclass

from app.core.contracts import ChatRequest
from app.routing.query_router import QueryPlan


@dataclass(frozen=True)
class ResponsePlan:
    needs_clarification: bool = False
    clarification_question: str | None = None
    answer_depth: str = "comprehensive"
    answer_style: str = "research_explainer"
    follow_up_questions: tuple[str, ...] = ()
    problem_solving: bool = False
    include_diagnosis: bool = False
    include_action_plan: bool = False
    include_risk: bool = False
    investigation_loop: bool = False
    max_iterations: int = 1
    tool_mode: str = "none"
    proposed_tools: tuple[str, ...] = ()
    approval_required: bool = False


def _last_user_turn(recent_turns: list[dict] | None) -> str:
    for turn in reversed(recent_turns or []):
        if turn.get("role") == "user":
            return str(turn.get("content") or "")
    return ""


def build_response_plan(request: ChatRequest, query_plan: QueryPlan, recent_turns: list[dict] | None, evidence_count: int) -> ResponsePlan:
    text = " ".join(request.message.lower().split())
    last_user = _last_user_turn(recent_turns).lower()

    if query_plan.conversation:
        return ResponsePlan(answer_depth="brief", answer_style="natural_conversation", follow_up_questions=("Apa yang ingin Anda bahas?", "Mau membahas Acenvers atau topik umum?"))

    deictic = any(marker in text for marker in ("yang ini", "yang tadi", "itu bagaimana", "bagaimana dengan itu", "yang dimaksud", "seperti tadi"))
    missing_context = deictic and not last_user
    very_short = len(text.split()) <= 3 and query_plan.scope in {"general", "research"}
    if missing_context or very_short:
        language = request.context.language_detected or "en"
        question = "Bisa sebutkan objek atau topik yang Anda maksud agar saya tidak salah memahami konteks?" if language == "id" else "Could you name the specific object or topic you mean so I can keep the context precise?"
        return ResponsePlan(needs_clarification=True, clarification_question=question, answer_depth="standard", answer_style="natural_conversation")

    task = query_plan.task_type
    problem_solving = task in {
        "technical_troubleshooting",
        "security_finding",
        "problem_diagnosis",
        "action_request",
        "incident_response",
        "implementation",
        "migration",
        "integration",
    }
    include_diagnosis = task in {
        "technical_troubleshooting",
        "security_finding",
        "problem_diagnosis",
        "incident_response",
    }
    include_action_plan = problem_solving or task in {"recommendation", "comparison", "architecture"}
    include_risk = task in {
        "security_finding",
        "recommendation",
        "action_request",
        "incident_response",
        "migration",
        "architecture",
    }

    if task == "technical_troubleshooting":
        tool_mode = "investigate"
        proposed_tools = ("inspect_repository", "inspect_code", "inspect_ci", "inspect_deployment", "compare_change")
        investigation_loop = True
        max_iterations = 3
        approval_required = False
    elif task == "security_finding":
        tool_mode = "security_audit"
        proposed_tools = ("inspect_repository", "inspect_code", "inspect_ci", "inspect_configuration", "correlate_finding")
        investigation_loop = True
        max_iterations = 3
        approval_required = False
    elif task == "incident_response":
        tool_mode = "incident_investigation"
        proposed_tools = ("inspect_repository", "inspect_code", "inspect_ci", "inspect_deployment", "inspect_configuration", "correlate_finding")
        investigation_loop = True
        max_iterations = 3
        approval_required = False
    elif task == "action_request":
        tool_mode = "plan_then_act"
        proposed_tools = ("inspect_repository", "inspect_ci", "prepare_change", "verify_change")
        investigation_loop = True
        max_iterations = 3
        approval_required = True
    elif task == "migration":
        tool_mode = "migration_planning"
        proposed_tools = ("retrieve_evidence", "inspect_repository", "inspect_configuration", "compare_change", "assess_risk", "verify_change")
        investigation_loop = True
        max_iterations = 3
        approval_required = True
    elif task == "implementation":
        tool_mode = "implementation_planning"
        proposed_tools = ("retrieve_evidence", "inspect_repository", "inspect_configuration", "prepare_change", "verify_change")
        investigation_loop = True
        max_iterations = 3
        approval_required = True
    elif task == "integration":
        tool_mode = "integration_analysis"
        proposed_tools = ("retrieve_context", "inspect_repository", "inspect_configuration", "compare_options", "assess_risk")
        investigation_loop = True
        max_iterations = 2
        approval_required = False
    elif task == "architecture":
        tool_mode = "architecture_reasoning"
        proposed_tools = ("retrieve_context", "retrieve_evidence", "compare_options", "assess_risk")
        investigation_loop = True
        max_iterations = 2
        approval_required = False
    elif task in {"recommendation", "comparison"}:
        tool_mode = "decision_support"
        proposed_tools = ("retrieve_evidence", "compare_options", "assess_risk")
        investigation_loop = True
        max_iterations = 2
        approval_required = False
    elif query_plan.scope in {"research", "mixed"}:
        tool_mode = "research"
        proposed_tools = ("retrieve_evidence", "cross_check_sources", "assess_freshness")
        investigation_loop = True
        max_iterations = 2
        approval_required = False
    else:
        tool_mode = "reason"
        proposed_tools = ("retrieve_context", "verify_claims")
        investigation_loop = False
        max_iterations = 1
        approval_required = False

    style = request.context.response_style
    if style:
        answer_style = style
    elif task in {"technical_troubleshooting", "security_finding", "problem_diagnosis", "incident_response", "implementation", "migration", "integration"}:
        answer_style = "investigation"
    elif task in {"recommendation", "comparison", "architecture"}:
        answer_style = "recommendation"
    else:
        answer_style = "research_explainer"

    if request.context.depth:
        depth = request.context.depth
    elif problem_solving:
        depth = "comprehensive"
    elif query_plan.scope == "first_party":
        depth = "standard"
    else:
        depth = "comprehensive"

    if query_plan.scope in {"first_party", "mixed"}:
        followups = ("Bagaimana komponen ini terhubung dengan Acenvers-Core?", "Apa implikasinya untuk implementasi atau operasi?")
    elif query_plan.scope == "research":
        followups = ("Apa dampaknya untuk organisasi saya?", "Kontrol apa yang perlu disiapkan?")
    elif problem_solving:
        followups = ("Mau saya susun langkah perbaikan prioritas?", "Mau saya bantu cek akar masalah berikutnya?")
    elif evidence_count == 0:
        followups = ()
    else:
        followups = ("Jelaskan lebih sederhana.", "Berikan contoh implementasi.")

    return ResponsePlan(
        answer_depth=depth,
        answer_style=answer_style,
        follow_up_questions=followups,
        problem_solving=problem_solving,
        include_diagnosis=include_diagnosis,
        include_action_plan=include_action_plan,
        include_risk=include_risk,
        investigation_loop=investigation_loop,
        max_iterations=max_iterations,
        tool_mode=tool_mode,
        proposed_tools=proposed_tools,
        approval_required=approval_required,
    )
