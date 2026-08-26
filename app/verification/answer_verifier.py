from __future__ import annotations

from dataclasses import dataclass, field
import re

from app.core.contracts import ChatRequest, Evidence
from app.routing.query_router import QueryPlan


@dataclass(frozen=True)
class VerificationFinding:
    code: str
    severity: str
    message: str


@dataclass
class VerificationResult:
    accepted: bool
    score: float
    findings: list[VerificationFinding] = field(default_factory=list)
    retry_recommended: bool = False


_CLAIM_MARKERS = re.compile(r"\b(is|are|means|requires|requires that|must|should|wajib|harus|adalah|merupakan|berlaku|memerlukan)\b", re.I)
_ACTION_COMPLETION = re.compile(r"\b(deployed|deploied|berhasil deploy|successfully deployed|fixed|sudah diperbaiki|sudah diubah|sudah dihapus|rollback selesai|executed|executed successfully|sudah dijalankan)\b", re.I)


def _contains_text(text: str, values: tuple[str, ...]) -> bool:
    lowered = text.lower()
    return any(v in lowered for v in values)


class AnswerVerifier:
    """Deterministic pre-send verifier for grounded AI responses.

    It does not prove truth by itself. It catches common failure modes before a
    response is surfaced and provides a structured signal for retry/re-plan.
    """

    def verify(self, request: ChatRequest, plan: QueryPlan, answer: str, evidence: list[Evidence]) -> VerificationResult:
        findings: list[VerificationFinding] = []
        score = 1.0
        text = answer.strip()

        if not text:
            findings.append(VerificationFinding("EMPTY_ANSWER", "critical", "Answer is empty."))
            return VerificationResult(False, 0.0, findings, True)

        if plan.scope in {"first_party", "mixed", "research"} and not evidence:
            findings.append(VerificationFinding("NO_EVIDENCE", "critical", "Research/first-party answer has no evidence."))
            score -= 0.7

        if len(text) > 18000:
            findings.append(VerificationFinding("OVERLONG", "medium", "Answer is unusually long for chat presentation."))
            score -= 0.1

        if _CLAIM_MARKERS.search(text) and not evidence and plan.scope not in {"conversation", "general"}:
            findings.append(VerificationFinding("UNSUPPORTED_CLAIM", "high", "Claim-like language appears without supporting evidence."))
            score -= 0.35

        if plan.scope == "research":
            requested = request.message.lower()
            jurisdictions = [e.jurisdiction for e in evidence if e.jurisdiction]
            if len(set(jurisdictions)) > 2:
                requested_regions = tuple(x for x in ("indonesia", "europe", "european union", "united states", "australia", "canada", "india", "saudi arabia") if x in requested)
                if requested_regions:
                    outside = [j for j in jurisdictions if j.lower() not in requested_regions and j.lower() not in {"global", "apec"}]
                    if outside:
                        findings.append(VerificationFinding("JURISDICTION_MIX", "medium", "Evidence spans unrelated jurisdictions; answer should scope the requested jurisdiction."))
                        score -= 0.15

        if plan.entities and plan.scope in {"first_party", "mixed"}:
            if not any(entity.replace("_", " ") in text.lower() for entity in plan.entities):
                findings.append(VerificationFinding("ENTITY_DROPPED", "medium", "Detected target entity is absent from the final answer."))
                score -= 0.1

        if plan.task_type in {"technical_troubleshooting", "security_finding", "problem_diagnosis"}:
            diagnostic_signals = {
                "diagnosis": bool(re.search(r"\b(root cause|penyebab|diagnos|hypothesis|kemungkinan)\b", text, re.I)),
                "evidence": bool(re.search(r"\b(evidence|bukti|terlihat|ditemukan|berdasarkan)\b", text, re.I)),
                "remediation": bool(re.search(r"\b(fix|perbaik|remediat|solusi|mitigat)\b", text, re.I)),
                "verification": bool(re.search(r"\b(verify|verifikasi|uji|test|validasi|cek ulang)\b", text, re.I)),
            }
            if sum(diagnostic_signals.values()) < 3:
                findings.append(VerificationFinding("WEAK_INVESTIGATION", "medium", "Problem-solving answer lacks a complete diagnosis/evidence/remediation/verification structure."))
                score -= 0.2
            if plan.task_type == "security_finding" and not diagnostic_signals["remediation"]:
                findings.append(VerificationFinding("MISSING_REMEDIATION", "high", "Security finding answer does not contain a clear remediation path."))
                score -= 0.2

        if plan.task_type in {"recommendation", "comparison"}:
            decision_signals = {
                "criteria": bool(re.search(r"\b(criteria|kriteria|requirement|kebutuhan|constraint)\b", text, re.I)),
                "tradeoffs": bool(re.search(r"\b(trade[- ]?off|kelebihan|kekurangan|risiko|biaya|cost)\b", text, re.I)),
                "recommendation": bool(re.search(r"\b(recommend|rekomend|pilih|sebaiknya|lebih cocok)\b", text, re.I)),
            }
            if sum(decision_signals.values()) < 2:
                findings.append(VerificationFinding("WEAK_DECISION_SUPPORT", "medium", "Recommendation/comparison answer lacks sufficient criteria, trade-offs, or explicit recommendation."))
                score -= 0.15

        if plan.scope == "research" and evidence:
            fresh_count = sum(e.freshness == "fresh" for e in evidence)
            if fresh_count == 0:
                findings.append(VerificationFinding("STALE_RESEARCH", "medium", "Research answer has no evidence explicitly marked fresh."))
                score -= 0.1

        if plan.task_type == "action_request" and _ACTION_COMPLETION.search(text):
            authorized = bool(request.authorization_context) and bool(request.requested_action)
            if not authorized:
                findings.append(VerificationFinding("UNAUTHORIZED_COMPLETION_CLAIM", "critical", "Answer claims an action was executed without explicit authorization context."))
                score -= 0.7

        accepted = score >= 0.65 and not any(f.severity == "critical" for f in findings)
        retry = not accepted and score >= 0.25
        return VerificationResult(accepted, max(0.0, min(1.0, score)), findings, retry)
