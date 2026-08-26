from __future__ import annotations

import re

from app.core.contracts import ChatRequest, Evidence


_CATALOG = [
    {"source_id":"acenvers-overview","title":"Acenvers platform overview","aliases":["acenvers","acenvers","platform","ekosistem","ecosystem","sistem acenvers"],"topics":["security","trust","quantum","ai","intelligence"],"kind":"platform","summary":"Acenvers is a global security, trust, post-quantum and intelligence ecosystem. The public experience covers products, services and research; Acenvers-Core is the shared private capability provider for explicitly Core-owned domains; Acenvers-AI is the chat-first intelligence layer with its own execution and evaluation ownership.","facets":["what is Acenvers","how Acenvers works","platform architecture","ecosystem"],"relationships":["contains:Acenvers Secure","contains:Acenvers Trust","contains:Acenvers Quantum","contains:NusaTes","contains:Acenvers Internal V11","contains:Acenvers-Core","contains:Acenvers-AI"],"url":"https://rina09-ux.github.io/WebsiteTes/platform.html"},
    {"source_id":"acenvers-secure","title":"Acenvers Secure","aliases":["secure","acenvers secure","security service","cloud security","application security","exposure management"],"topics":["security","cloud","application","risk","exposure","vulnerability"],"kind":"product_service","summary":"Acenvers Secure is the security capability family for discovery, exposure management, cloud security, application security, vulnerability context, risk and remediation workflows.","facets":["product","service","security","cloud","application security"],"relationships":["uses:Acenvers-Core","advised-by:Acenvers-AI","connects-to:NusaTes"],"url":"https://rina09-ux.github.io/WebsiteTes/service-secure.html"},
    {"source_id":"acenvers-trust","title":"Acenvers Trust","aliases":["trust","regulatory intelligence","compliance","evidence","audit","governance"],"topics":["regulation","compliance","evidence","audit","governance"],"kind":"product_service","summary":"Acenvers Trust covers regulatory intelligence, compliance readiness, evidence, audit and governance workflows, connecting obligations to controls and evidence.","facets":["product","service","regulation","compliance","audit"],"relationships":["maps-to:Regulatory Graph","uses:Acenvers-Core","advised-by:Acenvers-AI"],"url":"https://rina09-ux.github.io/WebsiteTes/service-trust.html"},
    {"source_id":"acenvers-quantum","title":"Acenvers Quantum","aliases":["quantum","pqc","post quantum","post-quantum","crypto agility","cryptographic migration"],"topics":["pqc","cryptography","quantum","inventory","migration","crypto agility"],"kind":"product_service","summary":"Acenvers Quantum covers cryptographic inventory, PQC readiness, dependency analysis, hybrid migration, validation and crypto-agility.","facets":["product","service","PQC","migration","cryptography"],"relationships":["maps-to:NIST PQC","uses:Crypto Inventory","advised-by:Acenvers-AI"],"url":"https://rina09-ux.github.io/WebsiteTes/service-quantum.html"},
    {"source_id":"nusatest","title":"NusaTes customer console","aliases":["nusates","nusa tes","customer console","customer portal","customer dashboard"],"topics":["customer","security posture","findings","risk","pqc","console"],"kind":"product_experience","summary":"NusaTes is the customer-facing console for security posture, findings, risk context and related Acenvers service experiences.","facets":["customer","dashboard","security","risk"],"relationships":["reads:Acenvers-Core","assistant:Acenvers-AI","serves:Customer"],"url":"https://rina09-ux.github.io/WebsiteTes/products.html"},
    {"source_id":"acenvers-internal","title":"Acenvers Internal V11","aliases":["internal v11","acenvers internal","control tower","executive dashboard","internal control tower"],"topics":["internal","executive","operations","finance","engineering","security","company"],"kind":"product_experience","summary":"Acenvers Internal V11 is the internal operating and executive control tower for company-wide security, commercial, engineering and operational visibility.","facets":["internal","executive","operations","finance","engineering"],"relationships":["reads:Acenvers-Core","assistant:Acenvers-AI","serves:Internal Teams"],"url":"https://rina09-ux.github.io/WebsiteTes/platform.html"},
    {"source_id":"acenvers-core","title":"Acenvers-Core","aliases":["core","acenvers core","system of record","control plane","authoritative core","backend"],"topics":["identity","tenant","api","security","commercial","audit","billing","platform operations"],"kind":"foundation","summary":"Acenvers-Core is the shared platform capability provider and control-plane foundation. It is authoritative for identity, tenant boundaries, security, commercial, audit and platform-operation domains explicitly owned by Core; specialized services retain ownership of their own domain logic. Customer/private context is retrieved only after authenticated delegation.","facets":["architecture","backend","data","identity","tenant","audit"],"relationships":["capability-provider-for:Acenvers","feeds:Acenvers-AI","feeds:NusaTes","feeds:Acenvers Internal V11"],"url":"https://rina09-ux.github.io/WebsiteTes/platform.html"},
    {"source_id":"acenvers-ai","title":"Acenvers-AI","aliases":["ai","acenvers ai","acenvers ai","copilot","assistant","agent","intelligence layer"],"topics":["ai","research","conversation","investigation","evidence","graph","tools","PQC","regulatory"],"kind":"intelligence","summary":"Acenvers-AI is the chat-first intelligence layer. It combines conversation, first-party Acenvers knowledge, Core context, graphs, approved research, security methods, evidence, bounded tools and human approval.","facets":["what is Acenvers-AI","how AI works","chat","research","investigation","assistant"],"relationships":["reads:Acenvers-Core","retrieves:Public Research","retrieves:First-party Knowledge","uses:Security Graph","uses:Regulatory Graph","uses:Evidence Engine"],"url":"https://github.com/rina09-ux/Acenvers-AI"},
    {"source_id":"acenvers-services","title":"Acenvers services","aliases":["services","service","layanan","layanan acenvers","professional services","managed services","advisory"],"topics":["assessment","advisory","implementation","managed security","incident response","threat intelligence","cloud security","application security","pqc migration","ai security","compliance readiness","training"],"kind":"services","summary":"Acenvers services include assessment, advisory, implementation, managed security, incident response, threat intelligence, cloud and application security, PQC migration, AI security, compliance readiness and training.","facets":["services","delivery model","consulting","managed service"],"relationships":["delivered-on:Products","uses:Acenvers-Core","supported-by:Acenvers-AI"],"url":"https://rina09-ux.github.io/WebsiteTes/resources.html"},
    {"source_id":"company-operating-model","title":"Acenvers company operating model","aliases":["company model","business model","operating model","cara kerja perusahaan","seluruh perusahaan","global company","global operating model"],"topics":["platform","products","services","partners","sales","finance","engineering","customer success","governance"],"kind":"company","summary":"Acenvers operating model connects one Core, one graph and one evidence model to many products, many services, customer lifecycle, company operations, partners and global regulatory intelligence.","facets":["company","business","global","operating model"],"relationships":["foundation:Acenvers-Core","intelligence:Acenvers-AI","products:Acenvers Product Families","services:Acenvers Services","governance:Global Regulatory Intelligence"],"url":"https://rina09-ux.github.io/WebsiteTes/platform.html"},
    {"source_id":"product-family","title":"Acenvers product family","aliases":["product family","produk acenvers","produk-produk acenvers","semua produk","all products","portfolio"],"topics":["secure","trust","quantum","nusatest","internal","core","ai"],"kind":"portfolio","summary":"The Acenvers product family is organized around Secure, Trust, Quantum/PQC, NusaTes customer experience, Acenvers Internal operations, Acenvers-Core foundation and Acenvers-AI intelligence.","facets":["portfolio","all products","products"],"relationships":["member:Acenvers Secure","member:Acenvers Trust","member:Acenvers Quantum","member:NusaTes","member:Acenvers Internal V11","member:Acenvers-Core","member:Acenvers-AI"],"url":"https://rina09-ux.github.io/WebsiteTes/products.html"},
    {"source_id":"global-knowledge-model","title":"Acenvers knowledge and evidence model","aliases":["knowledge model","evidence model","graph","regulatory graph","security graph","business graph","service graph","research plane"],"topics":["knowledge","evidence","graph","research","regulatory","business","service","security"],"kind":"architecture","summary":"Acenvers-AI reasons across structured Core data, Security Graph, Regulatory Graph, Business Graph, Service Graph, Evidence Fabric and semantic research retrieval. The same evidence can be rendered in different languages.","facets":["architecture","knowledge","graphs","evidence","AI reasoning"],"relationships":["feeds:Acenvers-AI","authoritative-source:Acenvers-Core","supports:Research","supports:PQC","supports:Regulatory Intelligence"],"url":"https://github.com/rina09-ux/Acenvers-AI"},
]


_STOP = {"apa","itu","saja","yang","dan","atau","untuk","dengan","the","a","an","of","to","di","ke","ini","itu","yang","tentang","jelaskan","ceritakan","bagaimana","kenapa","mengapa","can","could","would","is","are"}

def _tokens(text: str) -> set[str]:
    return {x for x in re.findall(r"[a-z0-9-]+", text.lower()) if len(x) > 2 and x not in _STOP}


def _phrase_bonus(query: str, aliases: list[str]) -> float:
    return sum(6.0 for alias in aliases if alias and alias in query)


class AcenversCatalogRetriever:
    """First-party semantic-ish retriever for Acenvers products, architecture and company model.

    This is intentionally deterministic: it is the trusted first-party grounding layer under the LLM,
    not a replacement for model reasoning.
    """

    async def retrieve(self, request: ChatRequest) -> tuple[list[dict], list[Evidence]]:
        query = " ".join(request.message.lower().split())
        qtokens = _tokens(query)
        scored: list[tuple[float, dict]] = []

        for item in _CATALOG:
            blob = " ".join([
                item["source_id"], item["title"], " ".join(item["aliases"]),
                " ".join(item["topics"]), item["summary"], " ".join(item["facets"]),
                " ".join(item["relationships"]),
            ]).lower()
            overlap = len(qtokens & _tokens(blob))
            score = overlap * 2.0 + _phrase_bonus(query, item["aliases"])
            if query in {"acenvers", "acenvers", "apa itu acenvers", "what is acenvers", "jelaskan acenvers"} and item["source_id"] in {"acenvers-overview", "product-family", "company-operating-model"}:
                score += 20
            if any(k in query for k in ("produk", "product", "portfolio", "produk-produk", "semua produk")) and item["kind"] in {"portfolio","product_service","product_experience","foundation","intelligence"}:
                score += 7
            if any(k in query for k in ("layanan", "service", "services", "jasa")) and item["kind"] in {"services","product_service"}:
                score += 8
            if any(k in query for k in ("arsitektur", "architecture", "cara kerja", "how it works", "hubungan", "terhubung", "connected")) and item["kind"] in {"platform","foundation","intelligence","architecture","company"}:
                score += 9
            if score > 0:
                scored.append((score, item))

        scored.sort(key=lambda row: (-row[0], row[1]["source_id"]))
        selected = [item for _, item in scored[:6]]
        evidence = [Evidence(source="Acenvers", object_id=item["source_id"], summary=item["title"], freshness="fresh", confidence=0.98, citation_uri=item["url"], source_type="acenvers_first_party") for item in selected]
        return selected, evidence
