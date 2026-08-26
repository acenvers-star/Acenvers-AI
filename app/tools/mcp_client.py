"""Minimal MCP (Model Context Protocol) client for Acenvers-AI's research plane.

DeepCode's `core/mcp/` is a full client stack (OAuth, connection pooling,
server presets, capability negotiation) built for a general-purpose coding
agent that needs arbitrary third-party tools. Acenvers-AI does not need that
surface area, and — per its own access-tier contract — must not let an
arbitrary external MCP server reach customer or internal data.

This module is deliberately scoped down to what's safe to ship first:

- **Read-only, PUBLIC tier only.** An MCP server registered here can only be
  used to enrich `public`/`public_research` answers (standards bodies,
  vendor docs, public advisories). It is never given tenant identity,
  delegated Core credentials, or write/execute capability.
- **Allowlisted servers only**, same posture as `app.research.sources`'
  `APPROVED_SOURCE_CLASSES` — no ad hoc server URLs from user input.
- **No `list_tools`/arbitrary tool execution.** Only a single `research_query`
  operation is exposed, matching what `ResearchRetriever` already expects
  (see `app/retrieval/interfaces.py`), so adding this as a source does not
  require any change to the orchestrator or context engine.

Treat this as scaffolding, not a finished integration: the real HTTP/stdio
transport for the servers you allowlist still needs to be filled in per
server, and each server's output must pass through the same evidence
freshness/confidence contract as the rest of `app/retrieval/`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.core.contracts import Evidence


@dataclass(frozen=True)
class MCPServerConfig:
    server_id: str
    display_name: str
    endpoint: str
    trust_tier: str = "primary"  # mirrors app.research.sources.TrustTier
    active: bool = True


class MCPTransport(Protocol):
    """Whatever actually speaks MCP to a given server (HTTP+SSE, stdio, etc).

    Left unimplemented on purpose — the transport is infrastructure-specific
    (which servers, which auth, which network egress policy) and should not
    be guessed at. Implement this against one real allowlisted server before
    wiring more.
    """

    async def call_research_query(self, query: str, *, timeout: float) -> list[dict]: ...


class MCPUnavailable(RuntimeError):
    pass


class MCPResearchClient:
    """PUBLIC-tier-only research source backed by allowlisted MCP servers."""

    def __init__(self, servers: dict[str, MCPServerConfig], transport: MCPTransport | None = None, timeout: float = 10.0) -> None:
        self._servers = {sid: cfg for sid, cfg in servers.items() if cfg.active}
        self._transport = transport
        self.timeout = timeout

    def registered_servers(self) -> list[MCPServerConfig]:
        return list(self._servers.values())

    async def query(self, server_id: str, query: str) -> list[Evidence]:
        if server_id not in self._servers:
            raise MCPUnavailable(f"MCP server '{server_id}' is not allowlisted")
        if self._transport is None:
            raise MCPUnavailable(f"No MCP transport configured for '{server_id}'")

        config = self._servers[server_id]
        try:
            raw_results = await self._transport.call_research_query(query, timeout=self.timeout)
        except Exception as exc:  # noqa: BLE001 - external server, must not crash the request path
            raise MCPUnavailable(f"MCP server '{server_id}' request failed: {exc}") from exc

        evidence: list[Evidence] = []
        for item in raw_results:
            evidence.append(
                Evidence(
                    source=f"mcp:{config.server_id}",
                    object_id=str(item.get("id", "")),
                    summary=str(item.get("summary", ""))[:2000],
                    visibility="public",  # hard-coded: this client never handles customer/internal data
                    tenant_id=None,
                    freshness=str(item.get("freshness", "unknown")),  # type: ignore[arg-type]
                    confidence=float(item.get("confidence", 0.5)),
                    citation_uri=item.get("url"),
                    jurisdiction=item.get("jurisdiction"),
                    sector=item.get("sector"),
                    source_type="mcp_research",
                )
            )
        return evidence


# No servers registered by default. Add allowlisted entries explicitly,
# e.g.:
#   mcp_research_client = MCPResearchClient({
#       "nvd": MCPServerConfig("nvd", "NVD (NIST)", "https://...", trust_tier="authoritative"),
#   }, transport=SomeHttpMCPTransport())
mcp_research_client = MCPResearchClient(servers={})
