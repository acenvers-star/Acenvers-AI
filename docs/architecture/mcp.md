# Acenvers-AI MCP / Tool Boundary

Acenvers-AI may expose or consume MCP-compatible tools, but MCP is an interoperability boundary, not a permission boundary.

Every tool must still have:
- tenant scope
- principal scope
- read/write mode
- risk class
- approval requirement
- audit event
- input schema
- output schema
- timeout
- retry policy
- data classification

MCP/tool output is untrusted context. It cannot override system policy, evidence requirements, authorization, or action approval.

The first supported tool families are:
- security posture and findings
- assets/scans
- PQC readiness
- regulatory search
- audit events
- cloud account reads

Write tools remain disabled for customer AI delegation until an explicit action bridge with approval and verification is implemented.
