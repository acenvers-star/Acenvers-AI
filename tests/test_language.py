from app.core.contracts import ChatContext, ChatRequest
from app.language.detection import detect_language


def test_detect_indonesian():
    assert detect_language("Apa itu PQC?") == "id"


def test_detect_english():
    assert detect_language("What is PQC?") == "en"


def test_detect_script_languages():
    assert detect_language("PQCとは何ですか？") == "ja"
    assert detect_language("PQC가 무엇인가요?") == "ko"
    assert detect_language("ما هو التشفير ما بعد الكم؟") == "ar"


def test_requested_language_overrides_text_detection():
    assert detect_language("Apa itu PQC?", requested="en") == "en"


def test_context_carries_language_request_and_locale():
    request = ChatRequest(
        message="What is NIST?",
        context=ChatContext(language_requested="en", locale="en-US"),
    )
    assert request.context.language_requested == "en"
    assert request.context.locale == "en-US"
