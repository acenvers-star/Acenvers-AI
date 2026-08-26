from app.security.redaction import redact


def test_redaction_removes_common_credentials():
    value = {"api_key": "secret", "nested": {"password": "pw", "safe": "ok"}, "tokenizer": "safe"}
    result = redact(value)
    assert result["api_key"] == "[REDACTED]"
    assert result["nested"]["password"] == "[REDACTED]"
    assert result["nested"]["safe"] == "ok"
    assert result["tokenizer"] == "safe"
