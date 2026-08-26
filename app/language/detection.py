from typing import Literal


LanguageCode = Literal["en", "id", "ja", "ko", "zh", "ar", "es", "fr"]


_ID_MARKERS = {
    "apa", "adalah", "yang", "dan", "atau", "untuk", "dengan", "saya", "kita", "anda", "bisa",
    "bagaimana", "kenapa", "mengapa", "jelaskan", "tentang", "dari", "ke", "di", "ini", "itu",
    "sebagai", "menggunakan", "kapan", "apakah", "boleh", "ingin", "mau",
}
_EN_MARKERS = {
    "what", "is", "are", "the", "and", "or", "for", "with", "how", "why", "explain", "about", "from",
    "can", "does", "do", "your", "my", "this", "that", "using", "when", "could", "would",
}


def detect_language(text: str, requested: str | None = None, locale: str | None = None) -> LanguageCode:
    """Detect response language; English remains canonical while presentation follows the user."""
    candidate = (requested or locale or "").lower().replace("_", "-")
    if candidate.startswith("id"):
        return "id"
    if candidate.startswith("ja"):
        return "ja"
    if candidate.startswith("ko"):
        return "ko"
    if candidate.startswith("zh"):
        return "zh"
    if candidate.startswith("ar"):
        return "ar"
    if candidate.startswith("es"):
        return "es"
    if candidate.startswith("fr"):
        return "fr"
    if candidate.startswith("en"):
        return "en"

    lowered = text.lower().strip()
    if any("\u3040" <= ch <= "\u30ff" for ch in text):
        return "ja"
    if any("\uac00" <= ch <= "\ud7af" for ch in text):
        return "ko"
    if any("\u4e00" <= ch <= "\u9fff" for ch in text):
        return "zh"
    if any("\u0600" <= ch <= "\u06ff" for ch in text):
        return "ar"

    if any(phrase in lowered for phrase in ("apa itu", "apa saja", "apakah", "bagaimana cara", "tolong jelaskan", "kenapa")):
        return "id"
    if any(phrase in lowered for phrase in ("what is", "what are", "how does", "how do", "why is", "why does", "please explain")):
        return "en"

    tokens = {token.strip(".,?!:;()[]{}\"") for token in lowered.split()}
    id_score = len(tokens & _ID_MARKERS)
    en_score = len(tokens & _EN_MARKERS)
    return "id" if id_score > en_score else "en"
