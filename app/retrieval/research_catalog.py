import asyncio
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

import httpx

from app.core.contracts import ChatRequest, Evidence
from app.core.settings import settings


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag.lower() in {"script", "style", "noscript", "svg"}:
            self._skip += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in {"script", "style", "noscript", "svg"} and self._skip:
            self._skip -= 1

    def handle_data(self, data: str) -> None:
        if not self._skip:
            text = " ".join(data.split())
            if text:
                self.parts.append(text)


def _extract_html(html: str, limit: int) -> str:
    parser = _TextExtractor()
    parser.feed(html)
    return " ".join(parser.parts)[:limit]


_STOPWORDS = {
    "apa", "itu", "ini", "yang", "dan", "atau", "untuk", "dengan", "dari", "ke",
    "di", "the", "of", "what", "is", "a", "an", "jelaskan", "jelasin", "tolong",
    "bisa", "kah", "bagaimana", "kenapa", "mengapa", "saya", "ingin", "tahu", "tentang",
}

_ALIASES = {
    "nist": {"nist", "national institute of standards and technology", "ai rmf", "csf"},
    "pqc": {"pqc", "post quantum", "post-quantum", "quantum cryptography", "ml-kem", "ml-dsa", "slh-dsa"},
    "ojk": {"ojk", "otoritas jasa keuangan", "perbankan indonesia"},
    "dora": {"dora", "digital operational resilience act"},
    "nis2": {"nis2", "nis 2", "network and information security directive"},
    "ai": {"ai", "artificial intelligence", "genai", "generative ai", "llm", "agent"},
}


class ResearchCatalogRetriever:
    def __init__(self, catalog_path: str | None = None) -> None:
        root = Path(__file__).resolve().parents[2]
        self.catalog_path = Path(catalog_path) if catalog_path else root / "research" / "catalog.json"
        self._cache: dict[str, tuple[float, str]] = {}

    def _catalog(self) -> dict:
        if not self.catalog_path.exists():
            return {"documents": []}
        return json.loads(self.catalog_path.read_text(encoding="utf-8"))

    @staticmethod
    def _tokens(text: str) -> set[str]:
        normalized = re.sub(r"[^a-z0-9-]+", " ", text.lower())
        return {
            token for token in normalized.split()
            if len(token) > 2 and token not in _STOPWORDS
        }

    @staticmethod
    def _matched_aliases(query: str) -> set[str]:
        normalized = query.lower()
        return {
            alias
            for alias, values in _ALIASES.items()
            if any(value in normalized for value in values)
        }

    async def _fetch(self, item: dict) -> str:
        if not settings.research_fetch_enabled or not item.get("url"):
            return ""
        parsed = urlparse(item["url"])
        approved_hosts = {
            urlparse(x["url"]).netloc.lower()
            for x in self._catalog().get("documents", [])
            if x.get("url")
        }
        if parsed.scheme != "https" or parsed.netloc.lower() not in approved_hosts:
            return ""
        loop_time = asyncio.get_running_loop().time()
        cached = self._cache.get(item["source_id"])
        if cached and cached[0] > loop_time:
            return cached[1]
        try:
            async with httpx.AsyncClient(
                timeout=settings.research_fetch_timeout_seconds,
                follow_redirects=True,
                max_redirects=3,
            ) as client:
                response = await client.get(
                    item["url"],
                    headers={"User-Agent": "Acenvers-AI-Research/0.3"},
                )
        except httpx.HTTPError:
            return ""
        final_host = urlparse(str(response.url)).netloc.lower()
        if response.status_code != 200 or final_host not in approved_hosts:
            return ""
        if "text/html" not in response.headers.get("content-type", "").lower():
            return ""
        text = _extract_html(response.text, settings.research_max_chars_per_source)
        self._cache[item["source_id"]] = (loop_time + 900, text)
        return text

    def _matches_scope(self, item: dict, request: ChatRequest) -> bool:
        ctx = request.context
        if ctx.jurisdiction and item.get("jurisdiction") and ctx.jurisdiction.lower() not in item["jurisdiction"].lower():
            return False
        if ctx.sector and item.get("sector") and ctx.sector.lower() not in item["sector"].lower():
            return False
        if ctx.framework and ctx.framework.lower() not in (
            item.get("title", "") + " " + " ".join(item.get("topics", []))
        ).lower():
            return False
        return True

    async def retrieve(self, request: ChatRequest) -> tuple[list[dict], list[Evidence]]:
        data = self._catalog()
        if not data.get("documents"):
            return [], []

        query = request.message.lower()
        query_tokens = self._tokens(request.message)
        matched_aliases = self._matched_aliases(query)
        scored: list[tuple[float, dict]] = []

        for item in data.get("documents", []):
            if not item.get("active", True) or item.get("trust_tier") != "authoritative":
                continue
            if not self._matches_scope(item, request):
                continue

            source_blob = " ".join([
                item.get("source_id", ""),
                item.get("title", ""),
                item.get("publisher", ""),
                " ".join(item.get("topics", [])),
                item.get("jurisdiction", "") or "",
                item.get("sector", "") or "",
                item.get("summary", ""),
            ])
            source_tokens = self._tokens(source_blob)
            token_overlap = len(query_tokens & source_tokens)

            alias_bonus = 0.0
            sid_title = (item.get("source_id", "") + " " + item.get("title", "")).lower()
            for alias in matched_aliases:
                if alias == "nist" and ("nist" in sid_title or item.get("publisher", "").lower() == "nist"):
                    alias_bonus += 12.0
                elif alias == "pqc" and ("pqc" in sid_title or "quantum" in sid_title):
                    alias_bonus += 12.0
                elif alias == "ojk" and "ojk" in sid_title:
                    alias_bonus += 12.0
                elif alias in {"dora", "nis2"} and alias in sid_title:
                    alias_bonus += 12.0
                elif alias == "ai" and any(term in sid_title for term in {"ai", "artificial intelligence", "genai"}):
                    alias_bonus += 8.0

            exact_phrase_bonus = 8.0 if query.strip() and query.strip() in source_blob.lower() else 0.0
            score = token_overlap * 2.0 + alias_bonus + exact_phrase_bonus
            if score > 0:
                scored.append((score, item))

        scored.sort(key=lambda row: (-row[0], row[1].get("source_id", "")))
        selected = [item for _, item in scored[: settings.research_max_sources_per_query]]

        async def enrich(item: dict) -> dict:
            enriched = dict(item)
            live_text = await self._fetch(item)
            if live_text:
                enriched["live_excerpt"] = live_text
                enriched["freshness"] = "fresh"
            else:
                enriched["freshness"] = "catalog_only"
            return enriched

        selected = await asyncio.gather(*(enrich(item) for item in selected))
        evidence = [
            Evidence(
                source=item.get("publisher", "approved-research"),
                object_id=item.get("source_id", "unknown"),
                summary=item.get("title", "Approved research source"),
                freshness="fresh" if item.get("freshness") == "fresh" else "stale",
                confidence=0.95 if item.get("freshness") == "fresh" else 0.75,
                citation_uri=item.get("url"),
                jurisdiction=item.get("jurisdiction"),
                sector=item.get("sector"),
                source_type="regulation_or_standard",
            )
            for item in selected
        ]
        return selected, evidence
