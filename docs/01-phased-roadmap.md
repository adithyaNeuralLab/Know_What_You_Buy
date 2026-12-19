# Phased Delivery Roadmap — Know What You Buy

This roadmap breaks **Know What You Buy** into three disciplined delivery phases so consumer trust, clinical accuracy, and latency SLAs are validated before expanding into conversational AI and B2B ecosystem APIs.

---

## Phase 1: MVP — Core Scan, OCR, Explainability & Baseline Score (`v0.1.0-mvp`)

**Goal:** Deliver a fast, trustworthy, non-alarmist barcode + label scanner covering packaged foods, cosmetics, and household products with transparent scoring and allergen protection.

| Workstream | Core Deliverables | Exit Criteria / KPIs |
|---|---|---|
| **Input & Barcode Layer** | EAN-8, EAN-13, UPC-A camera scanning + checksum verification; federated lookup across Open Food Facts, Open Beauty Facts, Open Products Facts; local offline cache; label photo fallback. | Barcode scan-to-result **< 3.0s** (p95); offline cache hit < 50ms. |
| **OCR & NER Pipeline** | Preprocessing (deskew, glare removal, denoising, CLAHE); Tesseract/PaddleOCR extraction; ingredient section isolation (stripping nutrition tables & marketing text); multilingual headers; fuzzy chemical spell repair; confidence score + manual correction screen. | **> 90%** ingredient F1 accuracy on clean labels; OCR scan-to-result **< 8.0s** (p95). |
| **Normalization Engine** | Canonical mapping for synonyms, trade names, INCI names, E-numbers/INS codes, and CAS numbers; nested parenthetical parsing; percentage & descending-weight rank extraction. | >= 95% exact/alias recall on top 500 common food/cosmetic/household ingredients. |
| **Curated Knowledge Base v1** | Expert-versioned monographs synthesizing FDA, EFSA, WHO/JECFA, EU CosIng, EWG Skin Deep, Codex Alimentarius, FSSAI (India), and PubChem with plain-language summary, function, evidence grade (`strong`/`moderate`/`limited`), dose context, hazard vs. exposure note, and citations. | 100% of active KB entries carry at least 1 authoritative citation & review date. |
| **Risk Flagging & Basic Score** | Major 9 + regional allergens, regulatory bans/restrictions by jurisdiction (`IN`/`US`/`EU`), endocrine/IARC/HFSS flags, Nutri-Score + NOVA food score & domain scores for cosmetics/household with tap-to-inspect factor breakdown. | 100% score explainability (every delta itemized); zero fear-based copy. |
| **Mobile-First UI & Accessibility** | Traffic-light dashboard, expandable ingredient cards, "Why this matters", WCAG 2.1 AA contrast, Text-to-Speech voice summary, English + Indian languages (Hindi, Tamil, Kannada, Bengali). | Lighthouse accessibility score >= 95. |

---

## Phase 2: Personalization, Safer Alternatives & Community Crowdsourcing (`v0.2.0-personalization`)

**Goal:** Make verdicts deeply relevant to individual and family health needs while closing product catalog gaps through moderated crowdsourcing.

| Workstream | Core Deliverables | Exit Criteria / KPIs |
|---|---|---|
| **User & Family Mode Profiles** | Separate profiles for primary user, children, elderly relatives, and pregnant/lactating members; allergies, dietary choices (vegan, vegetarian, halal, gluten-free, Jain), medical conditions (diabetes, hypertension, celiac, eczema, asthma), skin type; AES-256-GCM encryption + GDPR/DPDP consent & erasure. | 100% allergy/dietary blocker recall in automated test suite; zero unencrypted health PII at rest. |
| **Non-Sponsored Alternatives Engine** | Same-category & sub-category safer swaps filtered by profile compatibility, price delta, and regional availability, strictly free of paid brand bias. | >= 80% of low-scoring (<50) scanned items surface at least 1 compatible higher-scoring swap. |
| **Product Not Found Crowdsourcing** | Guided 3-photo capture (front pack, back ingredient panel, barcode close-up) with OCR pre-fill, automated abuse/quality checks, and expert/moderator approval queue. | < 24h median moderation turnaround for high-demand barcodes. |
| **Comparison, Shopping List & In-Store Mode** | Side-by-side 2+ product comparison; rapid in-store scan verdict banner; shopping list with healthy swap streaks (non-manipulative gamification). | < 2 taps to compare any two scanned items. |
| **Offline Sync & Recalls Feed** | Service Worker / local SQLite offline sync for top 10,000 regional barcodes; official agency Recall & Safety Notice feed (FSSAI, FDA, CPSC, EU Safety Gate) + regulatory change alerts. | Works offline in low-signal grocery aisles; recalls ingested within 6h of agency publication. |

---

## Phase 3: Grounded RAG Intelligence, Cumulative Exposure, Claim Audits & Ecosystem APIs (`v0.3.0-intelligence` -> `v1.0.0`)

**Goal:** Evolve from single-product scanning into longitudinal exposure intelligence, anti-greenwashing verification, verified conversational Q&A, and B2B/research ecosystem scale.

| Workstream | Core Deliverables | Exit Criteria / KPIs |
|---|---|---|
| **Grounded RAG Conversational Assistant** | Vector + lexical retrieval strictly over the versioned Knowledge Base + active product context; refuses unsupported claims; embeds citations, evidence grades, uncertainty disclosures, and medical disclaimer. | **0% hallucinated citations** on red-team safety benchmark; >= 96% citation faithfulness. |
| **Pantry & Cosmetic Shelf Cumulative Exposure** | Tracks aggregate daily intake of sugar, sodium, caffeine, and repeated additives across scanned history/pantry; cross-product ingredient interaction alerts (e.g., Retinol + AHA/BHA, Bleach + Ammonia/Acid). | Real-time interaction detection across all saved shelf items. |
| **Greenwashing & Misleading Claims Detector** | Automated front-of-pack claim verification ("Natural", "Sugar-Free", "No Preservatives", "Paraben-Free", "Reef-Safe", "Hypoallergenic") against normalized ingredients & nutrition facts. | >= 92% precision on curated claim-contradiction test suite. |
| **Sustainability & Ethical Layer** | Palm oil / RSPO status, microplastics detection, cruelty-free indicators, packaging recyclability, and carbon footprint tiering. | Transparent separation between health score and eco metadata. |
| **Ecosystem Integrations & B2B APIs** | Manifest V3 Browser Extension for online shopping; opt-in wearable/fitness glucose context integration (explicit consent); dermatologist & dietitian referral directory; expert-verified community Q&A; versioned B2B REST API for retailers, NGOs, and academic researchers. | 99.9% API uptime SLA; rate-limited B2B keys with strict anti-bias usage terms. |
