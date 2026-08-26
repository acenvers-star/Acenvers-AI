import asyncio

from app.core.contracts import ChatRequest
from app.retrieval.acenvers_catalog import AcenversCatalogRetriever


def test_whole_ecosystem_query_returns_multiple_first_party_nodes() -> None:
    retriever = AcenversCatalogRetriever()
    results, evidence = asyncio.run(retriever.retrieve(ChatRequest(message="Jelaskan seluruh sistem dan produk Acenvers dari A sampai Z")))
    ids = {item["source_id"] for item in results}
    assert "acenvers-overview" in ids
    assert "product-family" in ids
    assert "acenvers-core" in ids
    assert "acenvers-ai" in ids
    assert len(evidence) >= 4


def test_core_ai_relationship_is_retrievable() -> None:
    retriever = AcenversCatalogRetriever()
    results, _ = asyncio.run(retriever.retrieve(ChatRequest(message="Bagaimana hubungan Acenvers-AI dengan Acenvers-Core?")))
    joined = " ".join(" ".join(item.get("relationships", [])) for item in results)
    assert "reads:Acenvers-Core" in joined or "feeds:Acenvers-AI" in joined


def test_services_query_prioritizes_services_nodes() -> None:
    retriever = AcenversCatalogRetriever()
    results, _ = asyncio.run(retriever.retrieve(ChatRequest(message="Apa saja layanan Acenvers?")))
    assert results
    assert results[0]["kind"] in {"services", "product_service"}
