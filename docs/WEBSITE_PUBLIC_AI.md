# Public Website AI boundary

The public WebsiteTes widget is intentionally different from customer/internal AI.

Public mode may answer only approved public/research questions and receives page context. It must not access tenant, account, billing, security findings, identity, private evidence, or internal company data.

Customer and internal experiences use the authenticated Core delegated-identity path.

Deployment should expose Acenvers-AI at the configured public AI origin/path and set WebsiteTes `window.ACENVERS_AI_BASE_URL` (or same-origin `/ai` reverse proxy).