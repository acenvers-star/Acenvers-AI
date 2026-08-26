from typing import Any

import httpx


class CoreUnavailable(RuntimeError):
    """Raised when Acenvers-Core cannot be reached safely."""


class CoreClient:
    def __init__(self, base_url: str, service_token: str | None = None, timeout: float = 15.0) -> None:
        if not base_url:
            raise ValueError("Acenvers-Core base URL is required")
        self.base_url = base_url.rstrip("/")
        self.service_token = service_token
        self.timeout = timeout

    def _headers(self, delegated_token: str | None = None) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        token = delegated_token or self.service_token
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    async def get(self, path: str, params: dict[str, Any] | None = None, delegated_token: str | None = None) -> Any:
        if not path.startswith("/"):
            raise ValueError("Core path must be absolute")
        try:
            async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
                response = await client.get(path, params=params, headers=self._headers(delegated_token))
        except httpx.HTTPError as exc:
            raise CoreUnavailable("Acenvers-Core is unavailable") from exc
        if response.status_code in {401, 403}:
            raise PermissionError("Acenvers-Core rejected the AI principal")
        if response.status_code >= 500:
            raise CoreUnavailable("Acenvers-Core returned a server error")
        response.raise_for_status()
        return response.json()
