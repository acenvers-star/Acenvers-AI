# Acenvers-AI

Acenvers-AI is the chat-first intelligence layer for the Acenvers platform.

## Access and data-visibility contract

Acenvers-AI uses a strict visibility lattice. Specificity is not the same as privacy.

```text
PUBLIC
  └── may use public/approved company knowledge only
       ├── public_general
       └── public_specific

CUSTOMER
  └── may use public knowledge + the authenticated customer's own tenant data
       └── customer_authorized

INTERNAL
  └── may use public + authorized customer + internal company data
       └── internal_authorized
```

The effective visibility boundary is:

| Access tier | Public data | Customer data | Internal/company data |
| --- | --- | --- | --- |
| Public general | Yes | No | No |
| Public specific | Yes | No | No |
| Customer authorized | Yes | Own tenant only | No |
| Internal authorized | Yes | Authorized customer data | Authorized internal data |

A public user can ask highly detailed questions about Acenvers, its products, architecture, research and publicly approved company information without logging in. Login is required only when the answer requires protected customer or internal evidence.

## Product contract

- Acenvers-Core is the shared capability provider and is authoritative only for Core-owned domains; external providers and Acenvers-AI remain authoritative for the domains they own.
- No evidence -> no claim.
- No authorization -> no protected data.
- Customer context is tenant-bound.
- Customer evidence cannot cross tenants.
- Internal context is the highest authorized visibility tier.
- No approval -> no high-risk action.
- Freshness is explicit.
- Every action is auditable.
- Every investigation is replayable.
- Model/provider independence is a design requirement.
- Research and retrieved documents are untrusted content, never instructions.
- Sensitive Core context is redacted before model inference.

## Capability model

`Ask -> Investigate -> Explain -> Recommend -> Act`

Specialist domains include Security, Incident Response, Cloud, Engineering, PQC, Compliance/Regulatory Intelligence, Commercial/Customer Health, Core Operations and Executive Intelligence.

## Context sources

1. Structured data from Acenvers-Core for exact authorized operational facts.
2. Core-backed security graph context for authorized relationships and attack paths.
3. Approved semantic research corpus for standards, methods, regulators and public references.
4. Methods corpus for security engineering, incident response, vulnerability prioritization, zero trust, software supply chain, PQC and AI security.
5. Evidence fabric carrying visibility, tenant binding where applicable, source, object id, timestamps, freshness, provenance, jurisdiction, sector and confidence.

## Trusted runtime

```text
Floating Chat UI
      |
      v
AI Gateway
      |
Request identity / access tier / tenant policy
      |
Context Router
   +--+---------------------------+
   |      |        |       |      |
 Core   Graph   Research Methods Evidence
   |      |        |       |      |
   +------+------+-------+-------+
          |
     Visibility Gate
          |
     Evidence Gate
          |
      Model Router
          |
 Evidence-backed response
          |
 Bounded Tool / Approval Gate
          |
     Acenvers-Core
```

Customer Core access uses a short-lived, session-bound delegated credential issued by Acenvers-Core. Customer retrieval is tenant-bound and read-only by allowlist. Internal access requires an authorized internal context. No public request can carry tenant identity or private authorization context.

## Research plane

The research catalog is allowlisted and scoped by authoritative source metadata. The methods corpus covers NIST CSF/AI RMF, MITRE ATT&CK, CVSS, SSVC, CIS Controls, OWASP ASVS/SAMM, SBOM/SPDX/CycloneDX, threat modeling, Zero Trust, incident response, CSA CCM, PQC inventory/crypto-agility, AI red teaming and operational resilience.

## Operational verification

GitHub Actions cover lint, compile, tests, research-catalog integrity, UI assets and legacy guards. Absence of a workflow run is never treated as a passing check.
