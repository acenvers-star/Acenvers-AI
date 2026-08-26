# Acenvers-AI Production Deployment Contract

Production runtime is expected behind `https://ai.acenvers.com` and must be reachable only through the production edge/ALB. The service authenticates requests through delegated Core authorization.

Required runtime contract:

- `NUSEC_AI_CORE_BASE_URL=https://api.acenvers.com`
- `NUSEC_AI_CORE_PUBLIC_BASE_URL=https://api.acenvers.com`
- `NUSEC_AI_CORE_AUTH_MODE=delegated`
- `NUSEC_AI_REQUIRE_DELEGATION_FOR_CHAT=true`
- CORS allows only `https://acenvers.com`, `https://app.acenvers.com`, and `https://internal.acenvers.com`.
- Model provider/name must be an explicitly selected production provider/model. The repository's `stub` provider is for non-production evaluation only.
- Provider API credentials must come from AWS Secrets Manager (or an equivalent deployment secret manager) and never from Git.
- Health endpoint must be exposed to the service load balancer so ECS can perform health checks.

Production acceptance requires: Core delegation success, tenant-scope enforcement, provider invocation, model timeout/retry behavior, structured audit logging, rate limiting, and failure isolation when the AI provider is unavailable.
