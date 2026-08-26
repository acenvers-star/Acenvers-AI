import asyncio

from app.context.engine import ContextEngine
from app.core.contracts import ChatRequest, Evidence
from app.retrieval.core_graph import CoreGraphRetriever
from app.retrieval.interfaces import CoreRetriever


class FakeCore:
    async def retrieve(self, request):
        return {"score": 99}, [Evidence(source="Core", object_id="summary", summary="summary", freshness="fresh", confidence=1.0)]


class FakeGraph:
    async def retrieve(self, request):
        return [{"type": "attack_path", "id": "ap-1"}], [Evidence(source="Core", object_id="graph:attack_path", summary="attack path", freshness="fresh", confidence=1.0)]


class FakeResearch:
    async def retrieve(self, request):
        return [{"source_id": "nist-pqc"}], [Evidence(source="NIST", object_id="nist-pqc", summary="PQC", freshness="fresh", confidence=.9)]


def test_context_engine_composes_all_trust_planes():
    async def run():
        bundle = await ContextEngine(core=FakeCore(), graph=FakeGraph(), research=FakeResearch()).build(ChatRequest(message="PQC risk"))
        assert bundle.structured["score"] == 99
        assert bundle.graph[0]["type"] == "attack_path"
        assert bundle.research[0]["source_id"] == "nist-pqc"
        assert len(bundle.evidence) == 3
    asyncio.run(run())
