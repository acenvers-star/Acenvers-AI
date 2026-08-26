import asyncio

from app.core.contracts import ChatRequest
from app.orchestration.engine import _is_casual
from app.retrieval.acenvers_catalog import AcenversCatalogRetriever
from app.retrieval.research_catalog import ResearchCatalogRetriever


def test_casual_classification() -> None:
    assert _is_casual("Halo, apa kabar?") is True
    assert _is_casual("Apa itu NIST?") is False
    assert _is_casual("Jelaskan DORA") is False


def test_nist_query_prefers_nist_sources() -> None:
    retriever = ResearchCatalogRetriever()
    request = ChatRequest(message="Apa itu NIST?")
    results, evidence = asyncio.run(retriever.retrieve(request))
    assert results
    assert evidence
    assert all(item["publisher"] == "NIST" for item in results[:3])


def test_unrelated_query_does_not_fallback_to_first_documents() -> None:
    retriever = ResearchCatalogRetriever()
    request = ChatRequest(message="Apa aturan tentang submarine cooking regulations on Mars?")
    results, evidence = asyncio.run(retriever.retrieve(request))
    assert results == []
    assert evidence == []


def test_pqc_query_returns_pqc_sources() -> None:
    retriever = ResearchCatalogRetriever()
    request = ChatRequest(message="Apa itu PQC dan bagaimana migrasinya?")
    results, _ = asyncio.run(retriever.retrieve(request))
    assert results
    assert any("pqc" in (item.get("source_id", "") + " " + item.get("title", "")).lower() for item in results)


def test_acenvers_service_query_returns_first_party_knowledge() -> None:
    retriever = AcenversCatalogRetriever()
    request = ChatRequest(message="Apa saja layanan Acenvers?")
    results, evidence = asyncio.run(retriever.retrieve(request))
    assert results
    assert evidence
    assert any(item["source_id"] in {"acenvers-services", "acenvers-secure", "acenvers-trust", "acenvers-quantum"} for item in results)
