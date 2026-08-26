from uuid import uuid4

from app.agent.deliberation import build_deliberation
from app.agent.repeat_guard import RepeatGuard
from app.context.engine import ContextBundle, ContextEngine
from app.core.contracts import ChatRequest, ChatResponse
from app.core.settings import settings
from app.gateway.router import ModelRouter
from app.language.detection import detect_language
from app.memory.conversation import memory
from app.memory.state import state_store
from app.observability.token_meter import check_budget
from app.orchestration.response_planner import ResponsePlan, build_response_plan
from app.public_research.policy import classify_access_tier
from app.routing.query_router import QueryPlan, build_query_plan
from app.traces.models import AITrace
from app.traces.store import trace_store
from app.verification.answer_verifier import AnswerVerifier


class Orchestrator:
    def __init__(self, router: ModelRouter, context: ContextEngine | None = None) -> None:
        self.router = router
        self.context = context or ContextEngine()
        self.verifier = AnswerVerifier()

    async def respond(self, request: ChatRequest) -> ChatResponse:
        trace_id = str(uuid4())
        state = state_store.get(request.conversation_id)
        response_language = detect_language(request.message, requested=request.context.language_requested or state.language, locale=request.context.locale)
        effective_tier = classify_access_tier(request)
        request = request.model_copy(update={"context": request.context.model_copy(update={"language_detected": response_language, "access_tier": effective_tier})})
        trace = AITrace(trace_id=trace_id, conversation_id=request.conversation_id, model=getattr(self.router.provider, "model", "safe-foundation"))
        memory.append(request.conversation_id, "user", request.message)
        recent_turns = [{"role": turn.role, "content": turn.content} for turn in memory.get(request.conversation_id)]
        plan: QueryPlan = build_query_plan(request, recent_turns, state)
        response_plan: ResponsePlan = build_response_plan(request, plan, recent_turns, evidence_count=0)
        trace.add("request.received", {"intent": request.intent, "scope": plan.scope, "entities": plan.entities, "resolved_from_state": plan.resolved_from_state, "task_type": plan.task_type, "actionability": plan.actionability, "access_tier": effective_tier, "language": response_language, "needs_clarification": response_plan.needs_clarification, "tool_mode": response_plan.tool_mode, "proposed_tools": response_plan.proposed_tools, "investigation_loop": response_plan.investigation_loop, "max_iterations": response_plan.max_iterations})

        if response_plan.needs_clarification and not plan.resolved_from_state:
            answer = response_plan.clarification_question or "Could you clarify what you mean?"
            trace.add("response.clarification", {"reason": "ambiguous_or_underspecified"})
            trace_store.put(trace)
            memory.append(request.conversation_id, "assistant", answer)
            state_store.update(request.conversation_id, language=response_language, scope=plan.scope, entities=plan.entities)
            return ChatResponse(answer=answer, intent=request.intent or "ask", conversation_id=request.conversation_id, confidence=1.0, evidence=[], freshness="unknown", needs_clarification=True, clarification_question=answer, follow_up_questions=list(response_plan.follow_up_questions), access_tier=effective_tier, language_requested=request.context.language_requested, language_detected=response_language, language_response=response_language, locale=request.context.locale, trace_id=trace_id)

        bundle = ContextBundle(structured={}, graph=[], research=[], evidence=[], methods=[], acenvers=[], plan=plan) if plan.conversation else await self.context.build(request, recent_turns, state)
        trace.add("context.built", {"scope": plan.scope, "task_type": plan.task_type, "access_tier": effective_tier, "structured": bool(bundle.structured), "graph_items": len(bundle.graph), "research_items": len(bundle.research), "methods_items": len(bundle.methods), "acenvers_items": len(bundle.acenvers), "evidence_items": len(bundle.evidence)})

        if plan.scope == "private_core_requested":
            answer = ({"en": "That question requires private environment data from Acenvers-Core. Please sign in to Acenvers Console so I can use your authorized tenant context.", "id": "Pertanyaan itu membutuhkan data environment privat dari Acenvers-Core. Silakan masuk ke Acenvers Console agar saya dapat menggunakan context tenant Anda yang terotorisasi."}).get(response_language, "That question requires private environment data from Acenvers-Core. Please sign in to Acenvers Console so I can use your authorized tenant context.")
            trace.add("response.private_boundary", {"reason": "authentication_required"})
            trace_store.put(trace)
            memory.append(request.conversation_id, "assistant", answer)
            return ChatResponse(answer=answer, intent=request.intent or "ask", conversation_id=request.conversation_id, confidence=1.0, evidence=[], freshness="unavailable", follow_up_questions=["Apa penjelasan umum tentang topik tersebut?", "Apa layanan Acenvers yang terkait?"], access_tier=effective_tier, language_requested=request.context.language_requested, language_detected=response_language, language_response=response_language, locale=request.context.locale, trace_id=trace_id)

        evidence, seen = [], set()
        for item in bundle.evidence:
            key = (item.source, item.object_id, item.visibility, item.tenant_id)
            if key not in seen:
                seen.add(key)
                evidence.append(item)

        response_plan = build_response_plan(request, plan, recent_turns, len(evidence))
        base_context = {"message": request.message, "mode": "conversation" if plan.conversation else plan.scope, "scope": plan.scope, "access_tier": effective_tier, "entities": list(plan.entities), "resolved_from_state": plan.resolved_from_state, "task_type": plan.task_type, "actionability": plan.actionability, "structured": bundle.structured, "graph": bundle.graph, "research": bundle.research, "methods": bundle.methods, "acenvers": bundle.acenvers, "evidence": [e.model_dump() for e in evidence], "recent_turns": recent_turns, "language": response_language, "depth": response_plan.answer_depth, "response_style": response_plan.answer_style, "problem_solving": response_plan.problem_solving, "include_diagnosis": response_plan.include_diagnosis, "include_action_plan": response_plan.include_action_plan, "include_risk": response_plan.include_risk, "follow_up_questions": list(response_plan.follow_up_questions), "tool_mode": response_plan.tool_mode, "proposed_tools": list(response_plan.proposed_tools), "investigation_loop": response_plan.investigation_loop, "approval_required": response_plan.approval_required, "requested_action": request.requested_action, "authorization_context": request.authorization_context, "language_policy": "Answer in the user's language. Keep official names, product names, standards, regulations, algorithms, identifiers and citations canonical/original."}
        deliberation = build_deliberation(base_context)
        base_context["deliberation"] = {"objective": deliberation.objective, "subproblems": list(deliberation.subproblems), "success_criteria": list(deliberation.success_criteria), "evidence_priorities": list(deliberation.evidence_priorities), "uncertainties": list(deliberation.uncertainties), "contradiction_checks": list(deliberation.contradiction_checks), "stop_conditions": list(deliberation.stop_conditions)}
        trace.add("deliberation.built", {"objective": deliberation.objective, "subproblems": len(deliberation.subproblems), "success_criteria": len(deliberation.success_criteria), "uncertainties": len(deliberation.uncertainties), "evidence_priorities": list(deliberation.evidence_priorities)})

        if plan.scope not in {"conversation", "first_party", "mixed", "research", "general"} and not evidence:
            answer = ({"en": "I do not have enough verified evidence to answer that safely.", "id": "Saya belum memiliki evidence terverifikasi yang cukup untuk menjawabnya dengan aman."}).get(response_language, "I do not have enough verified evidence to answer that safely.")
            trace.add("response.blocked", {"reason": "no_verified_evidence"})
            trace_store.put(trace)
            memory.append(request.conversation_id, "assistant", answer)
            return ChatResponse(answer=answer, intent=request.intent or "ask", conversation_id=request.conversation_id, confidence=0.0, evidence=[], freshness="unavailable", follow_up_questions=list(response_plan.follow_up_questions), access_tier=effective_tier, language_requested=request.context.language_requested, language_detected=response_language, language_response=response_language, locale=request.context.locale, trace_id=trace_id)

        answer = ""
        verification = None
        repeat_guard = RepeatGuard()
        max_iterations = response_plan.max_iterations if response_plan.investigation_loop else 1
        for iteration in range(1, max_iterations + 1):
            payload = dict(base_context)
            payload["reasoning_iteration"] = iteration
            payload["reasoning_instruction"] = ("Operate as an expert investigator and decision-maker. Use the supplied deliberation plan as a problem-solving scaffold. Test the leading hypothesis against the evidence, actively look for contradictions and missing information, and prefer the explanation that requires the fewest unsupported assumptions. Do not invent tool results. Distinguish facts, hypotheses, recommendations, and verified outcomes. For problem solving, produce diagnosis, evidence, remediation, verification, and residual risk. For recommendations, compare alternatives fairly and state trade-offs. For research, respect jurisdiction, sector, date and source scope.")
            if verification is not None:
                payload["previous_verification_findings"] = [f.message for f in verification.findings]
                payload["previous_verification_score"] = verification.score
            estimated_tokens, over_budget = check_budget(payload, budget_tokens=settings.context_token_budget, trace_id=trace_id, conversation_id=request.conversation_id)
            if over_budget:
                trace.add("model.context_over_budget", {"estimated_tokens": estimated_tokens, "budget_tokens": settings.context_token_budget, "iteration": iteration})
            answer = await self.router.generate(request, payload)
            verification = self.verifier.verify(request, plan, answer, evidence)
            trace.add("answer.iteration", {"iteration": iteration, "accepted": verification.accepted, "score": verification.score, "findings": [f.code for f in verification.findings], "retry_recommended": verification.retry_recommended})
            if verification.accepted or not verification.retry_recommended:
                break
            loop_guidance = repeat_guard.record([f.code for f in verification.findings], verification.score)
            if loop_guidance:
                trace.add("model.repeat_detected", {"iteration": iteration, "repeat_count": repeat_guard.repeat_count()})
                base_context["loop_guidance"] = loop_guidance

        assert verification is not None
        if not verification.accepted:
            answer = ({"en": "I could not produce a sufficiently grounded answer from the evidence available. I can narrow the problem, inspect additional authorized context, or continue after more verified evidence is available.", "id": "Saya belum dapat menghasilkan jawaban yang cukup ter-grounding dari evidence yang tersedia. Saya bisa mempersempit masalah, memeriksa context terotorisasi tambahan, atau melanjutkan setelah evidence terverifikasi tersedia."}).get(response_language, "I could not produce a sufficiently grounded answer from the evidence available.")
            trace.add("response.safe_fallback", {"reason": "verification_failed", "iterations": max_iterations})

        memory.append(request.conversation_id, "assistant", answer)
        state_store.update(request.conversation_id, language=response_language, scope=plan.scope, entities=plan.entities, object_type=request.context.object_type, object_id=request.context.object_id, topics=list(plan.entities))
        trace.add("model.completed", {"scope": plan.scope, "task_type": plan.task_type, "access_tier": effective_tier, "language": response_language, "evidence_count": len(evidence), "answer_depth": response_plan.answer_depth, "resolved_from_state": plan.resolved_from_state, "iterations": max_iterations})
        trace_store.put(trace)
        freshness = "fresh" if any(e.freshness == "fresh" for e in evidence) else ("stale" if evidence else "unknown")
        return ChatResponse(answer=answer, intent=request.intent or "ask", conversation_id=request.conversation_id, confidence=min(max(verification.score, 0.0), 1.0), evidence=evidence, freshness=freshness, follow_up_questions=list(response_plan.follow_up_questions), access_tier=effective_tier, language_requested=request.context.language_requested, language_detected=response_language, language_response=response_language, locale=request.context.locale, trace_id=trace_id)
