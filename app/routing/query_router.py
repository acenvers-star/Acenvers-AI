from dataclasses import dataclass
import re

from app.core.contracts import ChatRequest
from app.memory.state import ConversationState


@dataclass(frozen=True)
class QueryPlan:
    scope: str
    conversation: bool
    needs_core: bool
    needs_research: bool
    needs_methods: bool
    entities: tuple[str, ...]
    reason: str
    resolved_from_state: bool = False
    task_type: str = "answer"
    actionability: str = "informational"


_CASUAL = re.compile(r"^(halo|hai|hi|hello|hei|selamat|apa kabar|terima kasih|makasih|thanks|oke|ok|mantap|siapa kamu|kamu siapa)\b", re.I)
_PRIVATE = re.compile(r"\b(saya|my|akun saya|environment saya|tenant saya|asset saya|finding saya|invoice saya|transaksi saya|posture saya|security score saya|dashboard saya|data saya|kode saya|repo saya|website saya|error saya)\b", re.I)
_DEICTIC = re.compile(r"\b(itu|tersebut|yang tadi|yang barusan|sebelumnya|dibandingkan|dibanding|yang mana|bagaimana kalau|kalau begitu)\b", re.I)
_PROBLEM = re.compile(r"\b(bug|error|gagal|failure|broken|rusak|tidak muncul|nggak muncul|tidak bekerja|nggak bekerja|crash|exception|403|404|500|timeout|blank|kosong|lambat|slow|issue|masalah|kendala|problem|error message|stack trace|outage|down|downtime)\b", re.I)
_CODE = re.compile(r"\b(kode|code|repo|repository|github|commit|pull request|function|fungsi|class|api|endpoint|javascript|typescript|python|css|html|yaml|ci|pipeline|workflow|lint|test|testing|build|deploy|deployment)\b", re.I)
_FINDING = re.compile(r"\b(vulnerability|kerentanan|cve|finding|temuan|security finding|misconfiguration|misconfig|injection|xss|csrf|ssrf|secret|credential|token|auth|authorization|tenant isolation|rce|privilege|permission)\b", re.I)
_RECOMMEND = re.compile(r"\b(rekomendasi|recommend|sebaiknya|apa yang harus|bagaimana cara|how should|best approach|langkah|step|solusi|solution|fix|perbaiki|perbaikan|prioritas|prioritize)\b", re.I)
_COMPARE = re.compile(r"\b(bandingkan|compare|versus|vs\.?|beda|perbedaan|lebih baik|which is better)\b", re.I)
_ACTION = re.compile(r"\b(lakukan|kerjakan|ubah|edit|hapus|buat|generate|deploy|rollback|patch|apply|execute|jalankan)\b", re.I)
_INCIDENT = re.compile(r"\b(incident|insiden|breach|kompromi|compromise|outage|downtime|service disruption|respons(e)? plan|containment|postmortem|post-mortem)\b", re.I)
_ARCHITECTURE = re.compile(r"\b(arsitektur|architecture|system design|design system|topologi|komponen|component map|dependency graph|data flow|trust boundary)\b", re.I)
_INTEGRATION = re.compile(r"\b(integrat(e|ion)|integrasikan|terhubung|hubungkan|connect|connector|webhook|sinkronisasi|sync|interop|interoperability)\b", re.I)
_IMPLEMENTATION = re.compile(r"\b(implement|implementasi|setup|configure|konfigurasi|provision|rollout|enable|aktifkan|instal|install|integrate)\b", re.I)
_MIGRATION = re.compile(r"\b(migrate|migration|migrasi|cutover|replatform|porting|upgrade|downgrade|compatibility)\b", re.I)
_RESEARCH = re.compile(r"\b(nist|nist csf|ai rmf|owasp|iso|dora|nis2|gdpr|ai act|cra|ojk|bssn|bank indonesia|pbi|pci dss|swift|hipaa|apra|osfi|cisa|sec|cert-in|sama|mitre|cvss|spdx|cyclonedx|regulasi|peraturan|standar|framework|compliance|pqc|quantum)\b", re.I)
_FIRST_PARTY = {
    "acenvers": {"acenvers", "acenvers"},
    "secure": {"secure", "acenvers secure", "cloud security", "application security"},
    "trust": {"trust", "regulatory intelligence", "compliance", "evidence", "audit"},
    "quantum": {"quantum", "pqc", "post quantum", "post-quantum", "crypto agility", "cryptography"},
    "nusatest": {"nusatest", "customer console", "customer portal"},
    "internal": {"acenvers internal", "internal v11", "control tower", "executive dashboard"},
    "core": {"acenvers core", "core", "system of record", "control plane", "api"},
    "ai": {"acenvers ai", "acenvers ai", "copilot", "ai assistant", "assistant", "agent"},
    "services": {"layanan", "service", "services", "produk", "products", "product", "fitur", "capability", "solusi", "solution"},
    "company": {"perusahaan", "company", "bisnis", "business", "ekosistem", "platform", "sistem", "arsitektur", "cara kerja", "how it works"},
}


def _contains_any(text: str, values: set[str]) -> bool:
    return any(value in text for value in values)


def _classify_task(text: str, *, private: bool, research: bool) -> tuple[str, str]:
    if _ACTION.search(text):
        return "action_request", "actionable"
    if _INCIDENT.search(text):
        return "incident_response", "actionable"
    if _FINDING.search(text) and (_CODE.search(text) or private):
        return "security_finding", "actionable"
    if _PROBLEM.search(text) and _CODE.search(text):
        return "technical_troubleshooting", "actionable"
    if _MIGRATION.search(text):
        return "migration", "actionable"
    if _INTEGRATION.search(text):
        return "integration", "actionable"
    if _IMPLEMENTATION.search(text):
        return "implementation", "actionable"
    if _ARCHITECTURE.search(text):
        return "architecture", "decision_support"
    if _COMPARE.search(text):
        return "comparison", "decision_support"
    if _RECOMMEND.search(text):
        return "recommendation", "decision_support"
    if _PROBLEM.search(text):
        return "problem_diagnosis", "actionable"
    if research:
        return "research", "informational"
    return "answer", "informational"


def build_query_plan(request: ChatRequest, recent_turns: list[dict] | None = None, state: ConversationState | None = None) -> QueryPlan:
    text = " ".join(request.message.lower().strip().split())
    if _CASUAL.match(text):
        return QueryPlan("conversation", True, False, False, False, (), "casual conversation", task_type="conversation")

    state = state or ConversationState()
    recent_text = " ".join(x.get("content", "") for x in (recent_turns or [])[-6:]).lower()
    combined = f"{recent_text} {text}".strip()
    entities: set[str] = set()
    for name, aliases in _FIRST_PARTY.items():
        if _contains_any(combined, aliases):
            entities.add(name)

    resolved_from_state = False
    if not entities and _DEICTIC.search(text) and state.entities:
        entities.update(state.entities)
        resolved_from_state = True

    private = bool(_PRIVATE.search(combined))
    research = bool(_RESEARCH.search(combined)) or resolved_from_state
    first_party = bool(entities)
    task_type, actionability = _classify_task(text, private=private, research=research)

    if private and request.context.mode in {"customer", "internal"}:
        return QueryPlan("private_core", False, True, research, first_party or research, tuple(sorted(entities)), "authenticated/private context", resolved_from_state, task_type, actionability)
    if private:
        return QueryPlan("private_core_requested", False, True, research, first_party or research, tuple(sorted(entities)), "private data requested from public context", resolved_from_state, task_type, actionability)
    if first_party and research:
        return QueryPlan("mixed", False, False, True, True, tuple(sorted(entities)), "first-party product question with external research context", resolved_from_state, task_type, actionability)
    if first_party:
        return QueryPlan("first_party", False, False, False, False, tuple(sorted(entities)), "Acenvers product/system/company knowledge", resolved_from_state, task_type, actionability)
    if research:
        return QueryPlan("research", False, False, True, True, tuple(sorted(entities)), "external standards/regulatory/security research", resolved_from_state, task_type, actionability)
    return QueryPlan("general", False, False, True, False, tuple(sorted(entities)), "general informative question", resolved_from_state, task_type, actionability)
