# Acenvers-AI Production P4-P10 Contract

## P4 Reliability

Health endpoint is liveness only. Production deployment should expose a separate platform readiness probe that confirms application process and Core dependency availability. Requests must retain bounded source fetch timeouts, memory/trace bounds and deterministic failure handling.

## P5 Security

Production configuration is fail-closed: real model provider required, Core delegated authorization required, canonical CORS origins required, evidence required, and high-risk actions require approval.

## P6 Recovery

AI is stateless by design. Conversation/state recovery must come from authoritative Core-backed data or approved persistence, not process-local assumptions.

## P7 Intelligence

Public, customer and internal access tiers remain separated. Browser-supplied tenant identity is never authoritative; Core delegation introspection is authoritative for private contexts. Research uses approved sources and factual/private responses require evidence.

## P8 CI/CD

Production deployment must compile/test the app and reject stub/mock/test model providers. Image tags should be immutable in production deployment metadata.

## P9 E2E

Website public AI → public tier; Customer Tower → customer delegation; Internal Tower → internal delegation. No cross-tier data may be exposed by the orchestrator or retrievers.

## P10 Launch gate

Do not launch until model credentials/provider, Core delegation endpoint, canonical CORS, evidence/research policy, health/readiness, and smoke tests are verified in the deployed environment.
