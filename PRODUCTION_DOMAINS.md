# Acenvers Testing Domains

This is the single domain contract used while the platform is being verified end-to-end.

- Public website: https://acenvers-website.vercel.app
- Customer Console: https://acenvers-customer.vercel.app
- Internal Control Tower: https://acenvers-internal.vercel.app
- Acenvers-Core API: https://acenvers-core-production.up.railway.app
- Acenvers-AI API: https://acenvers-ai-production.up.railway.app

All application configuration, OAuth callbacks, CORS allowlists, redirects, and smoke tests must use these testing hosts. Do not introduce the future .com hosts until an intentional production domain migration is executed as one coordinated change.
