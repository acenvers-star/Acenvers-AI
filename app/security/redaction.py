from collections.abc import Mapping
from typing import Any


EXACT_SENSITIVE_KEYS = {
    "password",
    "passwd",
    "secret",
    "token",
    "api_key",
    "apikey",
    "private_key",
    "client_key",
    "access_key",
    "credential",
    "authorization",
    "cookie",
}
SENSITIVE_SUFFIXES = (
    "_password",
    "_passwd",
    "_secret",
    "_token",
    "_api_key",
    "_apikey",
    "_private_key",
    "_client_key",
    "_access_key",
    "_credential",
    "_authorization",
    "_cookie",
)


def _sensitive(key: str) -> bool:
    normalized = key.lower().replace("-", "_")
    return normalized in EXACT_SENSITIVE_KEYS or normalized.endswith(SENSITIVE_SUFFIXES)


def redact(value: Any, max_depth: int = 8) -> Any:
    if max_depth <= 0:
        return "[REDACTED_DEPTH]"
    if isinstance(value, Mapping):
        return {
            str(key): "[REDACTED]" if _sensitive(str(key)) else redact(item, max_depth - 1)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact(item, max_depth - 1) for item in value]
    if isinstance(value, tuple):
        return [redact(item, max_depth - 1) for item in value]
    return value
