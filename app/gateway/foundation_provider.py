from __future__ import annotations

from typing import Any

from app.core.contracts import ChatRequest


class FoundationProvider:
    """Deterministic evidence-grounded fallback used when no production LLM is configured."""

    async def generate(self, request: ChatRequest, context: dict[str, Any]) -> str:
        language = context.get("language", "en")
        scope = context.get("scope", "general")
        items = list(context.get("acenvers", []))
        evidence = list(context.get("evidence", []))
        entities = list(context.get("entities", []))
        question = request.message.strip()

        if not items:
            if language == "id":
                return "Saya belum memiliki knowledge terverifikasi yang cukup untuk menjawab pertanyaan itu."
            return "I do not have enough verified knowledge to answer that question yet."

        by_kind: dict[str, list[dict]] = {}
        for item in items:
            by_kind.setdefault(item.get("kind", "knowledge"), []).append(item)

        def titles(rows: list[dict], limit: int = 6) -> str:
            return ", ".join(row.get("title", "") for row in rows[:limit] if row.get("title"))

        if language == "id":
            if scope == "first_party" and any(k in question.lower() for k in ("produk", "portfolio", "produk-produk")):
                family = by_kind.get("portfolio", [])
                if family:
                    return f"Acenvers memiliki portfolio yang saling terhubung: {family[0].get('summary', '')}"
            if scope == "first_party" and any(k in question.lower() for k in ("layanan", "service", "jasa")):
                services = by_kind.get("services", []) + by_kind.get("product_service", [])
                if services:
                    return "Layanan Acenvers mencakup " + ", ".join(
                        row.get("summary", "") for row in services[:3]
                    )
            if scope == "first_party" and entities:
                primary = items[0]
                relationships = "; ".join(primary.get("relationships", []))
                answer = primary.get("summary", "")
                if relationships:
                    answer += f" Hubungan utamanya: {relationships}."
                return answer
            if scope == "mixed":
                return (
                    f"Untuk konteks Acenvers, sumber first-party yang paling relevan adalah {titles(items)}. "
                    "Saya juga akan memisahkan penjelasan capability Acenvers dari requirement eksternal atau regulatory context yang terkait."
                )
            return f"Berdasarkan knowledge yang terverifikasi, topik ini paling terkait dengan {titles(items)}."

        if scope == "first_party" and any(k in question.lower() for k in ("product", "portfolio", "all products")):
            family = by_kind.get("portfolio", [])
            if family:
                return f"Acenvers has an integrated product portfolio. {family[0].get('summary', '')}"
        if scope == "first_party" and any(k in question.lower() for k in ("service", "services")):
            services = by_kind.get("services", []) + by_kind.get("product_service", [])
            if services:
                return "Acenvers services include: " + " ".join(row.get("summary", "") for row in services[:3])
        if scope == "first_party" and entities:
            primary = items[0]
            relationships = "; ".join(primary.get("relationships", []))
            answer = primary.get("summary", "")
            if relationships:
                answer += f" Key relationships: {relationships}."
            return answer
        if scope == "mixed":
            return (
                f"For Acenvers context, the most relevant first-party knowledge is {titles(items)}. "
                "External standards or regulatory requirements should be interpreted separately from Acenvers capability claims."
            )
        return f"Based on verified knowledge, this question is primarily related to {titles(items)}."
