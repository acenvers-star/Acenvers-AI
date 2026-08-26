from typing import Protocol

from app.core.contracts import ChatRequest, Evidence


class CoreRetriever(Protocol):
    async def retrieve(self, request: ChatRequest) -> tuple[dict, list[Evidence]]: ...


class GraphRetriever(Protocol):
    async def retrieve(self, request: ChatRequest) -> tuple[list[dict], list[Evidence]]: ...


class ResearchRetriever(Protocol):
    async def retrieve(self, request: ChatRequest) -> tuple[list[dict], list[Evidence]]: ...


class MethodsRetriever(Protocol):
    async def retrieve(self, request: ChatRequest) -> tuple[list[dict], list[Evidence]]: ...
