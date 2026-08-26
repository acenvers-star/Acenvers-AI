from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Iterator


@dataclass(frozen=True)
class QuestionCase:
    case_id: str
    prompt: str
    language: str
    entity: str
    task: str
    persona: str
    context_mode: str
    difficulty: str
    domain: str


LANGUAGES = ("id", "en", "ja", "ko", "zh", "es", "fr", "ar")
ENTITIES = (
    "Acenvers",
    "Acenvers Secure",
    "Acenvers Trust",
    "Acenvers Quantum",
    "Acenvers AI",
    "Acenvers-Core",
    "NusaTest",
    "Acenvers Internal",
    "customer console",
    "executive dashboard",
    "developer workflow",
    "finance workflow",
    "security findings",
    "website platform",
)
TASKS = (
    "explain",
    "troubleshoot",
    "security_audit",
    "architecture",
    "integration",
    "recommendation",
    "comparison",
    "research",
    "implementation",
    "migration",
    "incident_response",
)
PERSONAS = (
    "customer",
    "ceo",
    "security_engineer",
    "developer",
    "finance",
    "compliance",
)
CONTEXT_MODES = (
    "public",
    "customer_tenant",
    "internal",
    "fresh_deployment",
    "post_incident",
    "pre_purchase",
    "migration",
)
DIFFICULTIES = ("basic", "intermediate", "advanced", "multi_step", "adversarial")
DOMAINS = (
    "product",
    "frontend",
    "backend",
    "api",
    "cloud",
    "ci_cd",
    "deployment",
    "identity",
    "security",
    "compliance",
    "pqc",
    "architecture",
    "operations",
    "business",
    "research",
)

_EN = {
    "explain": "Explain {entity} for a {persona} in {domain}, and state what evidence you would use.",
    "troubleshoot": "{entity} has a {domain} problem in {context}: {symptom}. Diagnose likely root causes, checks, fix, and verification.",
    "security_audit": "Audit {entity} for {domain} security risks in {context}. Separate confirmed evidence, hypotheses, remediation, and residual risk.",
    "architecture": "How should {entity} fit into a wider Acenvers architecture for {persona}, especially around {domain}?",
    "integration": "How would you integrate {entity} with the surrounding Acenvers stack for {domain}? Include boundaries and failure modes.",
    "recommendation": "Recommend the best approach for {persona} using {entity} for {domain}; compare trade-offs, risks, and operational impact.",
    "comparison": "Compare two reasonable ways to use {entity} for {domain}. Which should {persona} choose and why?",
    "research": "Research the authoritative requirements relevant to {entity} and {domain} in {context}. State scope, date sensitivity, conflicts, and evidence.",
    "implementation": "Give an implementation plan for {entity} in {domain} for {persona}, including prerequisites, rollout, tests, and rollback.",
    "migration": "Plan a safe migration involving {entity} for {domain}. Identify dependencies, compatibility risks, checkpoints, and verification.",
    "incident_response": "An incident involves {entity} in {domain}. Build a response plan with containment, diagnosis, evidence preservation, remediation, and recovery verification.",
}

_ID = {
    "explain": "Jelaskan {entity} untuk {persona} pada domain {domain}, dan sebutkan evidence yang harus dipakai.",
    "troubleshoot": "{entity} mengalami masalah {domain} dalam konteks {context}: {symptom}. Diagnosa akar masalah, pemeriksaan, perbaikan, dan verifikasinya.",
    "security_audit": "Audit {entity} untuk risiko keamanan pada {domain} dalam konteks {context}. Pisahkan fakta terkonfirmasi, hipotesis, remediasi, dan residual risk.",
    "architecture": "Bagaimana {entity} seharusnya ditempatkan dalam arsitektur Acenvers untuk {persona}, khususnya pada {domain}?",
    "integration": "Bagaimana mengintegrasikan {entity} dengan stack Acenvers di sekitar {domain}? Sertakan boundary dan failure mode.",
    "recommendation": "Berikan rekomendasi terbaik untuk {persona} yang menggunakan {entity} pada {domain}; bandingkan trade-off, risiko, dan dampak operasi.",
    "comparison": "Bandingkan dua pendekatan yang masuk akal untuk memakai {entity} pada {domain}. Mana yang sebaiknya dipilih {persona} dan mengapa?",
    "research": "Teliti persyaratan otoritatif terkait {entity} dan {domain} dalam konteks {context}. Jelaskan scope, sensitivitas tanggal, konflik, dan evidence.",
    "implementation": "Buat rencana implementasi {entity} untuk {domain} bagi {persona}, termasuk prasyarat, rollout, pengujian, dan rollback.",
    "migration": "Rancang migrasi aman yang melibatkan {entity} untuk {domain}. Identifikasi dependency, risiko kompatibilitas, checkpoint, dan verifikasi.",
    "incident_response": "Terjadi insiden yang melibatkan {entity} pada {domain}. Buat rencana containment, diagnosis, preservasi evidence, remediasi, dan verifikasi pemulihan.",
}

_SYMPTOMS = (
    "the feature is blank",
    "requests return 500",
    "clicks do nothing",
    "values disagree between views",
    "deployment passes but runtime fails",
    "authentication loops",
    "a security finding appeared unexpectedly",
    "performance degraded after a change",
)

_SYMPTOMS_ID = (
    "fitur tampil kosong",
    "request mengembalikan 500",
    "klik tidak melakukan apa-apa",
    "nilai antar halaman berbeda",
    "deploy berhasil tetapi runtime gagal",
    "autentikasi berputar terus",
    "muncul temuan security yang tidak terduga",
    "performa menurun setelah perubahan",
)

_FIELDS = (LANGUAGES, ENTITIES, TASKS, PERSONAS, CONTEXT_MODES, DIFFICULTIES, DOMAINS)


def question_space_size() -> int:
    size = 1
    for values in _FIELDS:
        size *= len(values)
    return size


def _decode_index(index: int) -> tuple[str, str, str, str, str, str, str]:
    if not 0 <= index < question_space_size():
        raise IndexError(index)
    values: list[str] = []
    remainder = index
    for field in reversed(_FIELDS):
        remainder, offset = divmod(remainder, len(field))
        values.append(field[offset])
    decoded = list(reversed(values))
    return tuple(decoded)  # type: ignore[return-value]


def _case_at(index: int) -> QuestionCase:
    language, entity, task, persona, context_mode, difficulty, domain = _decode_index(index)
    symptom_idx = index % len(_SYMPTOMS)
    if language == "id":
        template = _ID[task]
        symptom = _SYMPTOMS_ID[symptom_idx]
    else:
        template = _EN[task]
        symptom = _SYMPTOMS[symptom_idx]
    prompt = template.format(entity=entity, persona=persona, domain=domain, context=context_mode, symptom=symptom)
    return QuestionCase(
        case_id=f"q{index + 1:07d}",
        prompt=prompt,
        language=language,
        entity=entity,
        task=task,
        persona=persona,
        context_mode=context_mode,
        difficulty=difficulty,
        domain=domain,
    )


def iter_question_cases() -> Iterator[QuestionCase]:
    for index in range(question_space_size()):
        yield _case_at(index)


def sample_question_cases(limit: int = 10000, stride: int = 7919) -> list[QuestionCase]:
    if limit <= 0:
        return []
    size = question_space_size()
    target = min(limit, size)
    stride = max(1, stride) % size
    if stride == 0:
        stride = 1
    out: list[QuestionCase] = []
    seen: set[int] = set()
    index = 0
    while len(out) < target:
        index = (index + stride) % size
        if index in seen:
            index = (index + 1) % size
        seen.add(index)
        out.append(_case_at(index))
    return out
