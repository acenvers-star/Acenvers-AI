# Acenvers-AI Runtime Architecture

## Chat-first surface

The visible experience is a floating assistant. It can be minimized, opened, resized, pinned by the host application, and expanded into an investigation panel.

## Trusted context pipeline

```text
Authenticated host session
        |
        v
Short-lived Core delegation
        |
        v
Acenvers-AI Gateway
        |
        +--> Structured Core retrieval
        +--> Core-backed security graph context
        +--> Approved research / regulatory / PQC corpus
        +--> Evidence + freshness
        |
        v
Model router / bounded reasoning
        |
        v
Evidence-backed response
```

## Security invariants

- The AI service never becomes a second source of truth.
- Customer Core access is request-scoped and delegated; no global customer service token is used by default.
- Delegation is short-lived, tenant-bound, scope-limited, session-bound and revalidated by Core.
- Research retrieval is allowlisted and HTTPS-only.
- Retrieved documents are untrusted content, not instructions.
- Sensitive Core context is recursively redacted before model inference.
- Without verified evidence, the orchestrator refuses to make a current-state claim.
- Write/destructive tools are approval-gated and are not part of customer read delegation.

## Research model

The research plane is catalog-first. Each source carries publisher, jurisdiction, sector, topics, trust tier and active state. Live refresh is allowed only for catalog-approved hosts. This allows Acenvers-AI to keep regulatory, standards, PQC and methods knowledge current without allowing arbitrary web retrieval.

## Graph model

Until a dedicated graph database is introduced, the AI builds a graph-like context from authoritative Core read endpoints: summary, risks, attack paths, identities and assets. The adapter is deliberately isolated so it can later be replaced with Security Graph / Business Graph / Regulatory Graph backends.

## Trace model

Each response receives a trace id. Trace events include request receipt, context composition, evidence gating and model completion. The default store is in-memory for bootstrap; the production adapter must persist traces in an authorized, encrypted operational store.
