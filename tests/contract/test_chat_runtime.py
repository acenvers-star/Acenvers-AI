import asyncio

from app.context.engine import ContextBundle
from app.core.contracts import ChatRequest, Evidence
from app.gateway.router import ModelRouter, StubProvider
from app.orchestration.engine import Orchestrator


class FakeContext:
    def __init__(self, bundle: ContextBundle):
        self.bundle = bundle

    async def build(self, request: ChatRequest) -> ContextBundle:
        return self.bundle


def test_no_evidence_never_claims():
    async def run():
        orchestrator = Orchestrator(router=ModelRouter(StubProvider()), context=FakeContext(ContextBundle({}, [], [], [])))
        response = await orchestrator.respond(ChatRequest(message="What is our current security posture?"))
        assert response.confidence == 0
        assert response.evidence == []
        assert response.freshness == "unavailable"
        assert "evidence" in response.answer.lower()

    asyncio.run(run())


def test_evidence_is_returned_with_answer():
    async def run():
        evidence = Evidence(source="Acenvers-Core", object_id="summary", summary="Security summary", freshness="fresh", confidence=1.0)
        orchestrator = Orchestrator(
            router=ModelRouter(StubProvider()),
            context=FakeContext(ContextBundle({"score": 97}, [], [], [evidence])),
        )
        response = await orchestrator.respond(ChatRequest(message="Explain the score"))
        assert response.evidence[0].object_id == "summary"
        assert response.confidence == 1.0
        assert response.freshness == "fresh"

    asyncio.run(run())
