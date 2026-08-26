import asyncio

from app.core.contracts import ChatRequest
from app.retrieval.research_catalog import ResearchCatalogRetriever


def test_research_catalog_returns_approved_evidence():
    async def run():
        items, evidence = await ResearchCatalogRetriever().retrieve(
            ChatRequest(message="What does NIST say about PQC migration?")
        )
        assert items
        assert evidence
        assert any("nist" in item["source_id"].lower() for item in items)
        assert all(e.confidence > 0 for e in evidence)

    asyncio.run(run())
