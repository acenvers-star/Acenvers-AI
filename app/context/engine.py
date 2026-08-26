from dataclasses import dataclass, field

from app.core.contracts import ChatRequest, Evidence
from app.context.pruner import context_pruner
from app.memory.state import ConversationState
from app.public_research.policy import can_access_evidence, classify_access_tier
from app.retrieval.interfaces import CoreRetriever, GraphRetriever, MethodsRetriever, ResearchRetriever
from app.routing.query_router import QueryPlan, build_query_plan


@dataclass
class ContextBundle:
    structured: dict
    graph: list[dict]
    research: list[dict]
    evidence: list[Evidence]
    methods: list[dict] = field(default_factory=list)
    acenvers: list[dict] = field(default_factory=list)
    plan: QueryPlan | None = None


class ContextEngine:
    def __init__(
        self,
        core: CoreRetriever | None = None,
        graph: GraphRetriever | None = None,
        research: ResearchRetriever | None = None,
        methods: MethodsRetriever | None = None,
        acenvers: ResearchRetriever | None = None,
    ) -> None:
        self.core = core
        self.graph = graph
        self.research = research
        self.methods = methods
        self.acenvers = acenvers

    @staticmethod
    def _filter_evidence(request: ChatRequest, evidence: list[Evidence]) -> list[Evidence]:
        tier = request.context.access_tier or classify_access_tier(request)
        return [
            item
            for item in evidence
            if can_access_evidence(
                access_tier=tier,
                evidence_visibility=item.visibility,
                evidence_tenant_id=item.tenant_id,
                request_tenant_id=request.context.tenant_id,
            )
        ]

    async def build(
        self,
        request: ChatRequest,
        recent_turns: list[dict] | None = None,
        state: ConversationState | None = None,
    ) -> ContextBundle:
        plan = build_query_plan(request, recent_turns, state)
        structured: dict = {}
        graph_items: list[dict] = []
        research_items: list[dict] = []
        methods_items: list[dict] = []
        acenvers_items: list[dict] = []
        evidence: list[Evidence] = []

        if plan.needs_core and plan.scope == "private_core":
            if self.core:
                structured, core_evidence = await self.core.retrieve(request)
                evidence.extend(core_evidence)
            if self.graph:
                graph_items, graph_evidence = await self.graph.retrieve(request)
                evidence.extend(graph_evidence)

        # Public requests never receive tenant-bound Core data. Customer and
        # internal requests can receive their authorized Core context.
        if plan.scope in {"first_party", "mixed", "research", "general", "private_core_requested"} and self.acenvers:
            acenvers_items, acenvers_evidence = await self.acenvers.retrieve(request)
            evidence.extend(acenvers_evidence)

        if plan.needs_research:
            if self.research:
                research_items, research_evidence = await self.research.retrieve(request)
                evidence.extend(research_evidence)
            if self.methods:
                methods_items, methods_evidence = await self.methods.retrieve(request)
                evidence.extend(methods_evidence)

        pruned_evidence = context_pruner.prune_evidence(
            self._filter_evidence(request, evidence), conversation_id=request.conversation_id
        )
        return ContextBundle(
            structured=structured,
            graph=context_pruner.prune_catalog_items(graph_items, conversation_id=request.conversation_id),
            research=context_pruner.prune_catalog_items(research_items, conversation_id=request.conversation_id),
            evidence=pruned_evidence,
            methods=context_pruner.prune_catalog_items(methods_items, conversation_id=request.conversation_id),
            acenvers=context_pruner.prune_catalog_items(acenvers_items, conversation_id=request.conversation_id),
            plan=plan,
        )
