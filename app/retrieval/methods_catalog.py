import json
from pathlib import Path

from app.core.contracts import ChatRequest, Evidence


class MethodsCatalogRetriever:
    def __init__(self, catalog_path: str | None = None) -> None:
        root = Path(__file__).resolve().parents[2]
        self.catalog_path = Path(catalog_path) if catalog_path else root / "research" / "methods.json"

    @staticmethod
    def _tokens(text: str) -> set[str]:
        return {t for t in text.lower().replace("/", " ").split() if len(t) > 3}

    async def retrieve(self, request: ChatRequest) -> tuple[list[dict], list[Evidence]]:
        if not self.catalog_path.exists():
            return [], []
        data = json.loads(self.catalog_path.read_text(encoding="utf-8"))
        tokens = self._tokens(request.message)
        scored: list[tuple[int, dict]] = []
        for item in data.get("methods", []):
            haystack = " ".join([item.get("name", ""), item.get("type", ""), " ".join(item.get("topics", []))])
            score = len(tokens & self._tokens(haystack))
            if score:
                scored.append((score, item))
        scored.sort(key=lambda x: (-x[0], x[1].get("id", "")))
        selected = [x[1] for x in scored[:6]]
        return selected, [
            Evidence(
                source="approved-method",
                object_id=item["id"],
                summary=item["name"],
                freshness="fresh",
                confidence=0.85,
            )
            for item in selected
        ]
