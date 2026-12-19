# Know What You Buy — Consumer Health & Product Transparency Platform

[![CI Status](https://github.com/adithyaNeuralLab/Know_What_You_Buy/actions/workflows/ci.yml/badge.svg)](https://github.com/adithyaNeuralLab/Know_What_You_Buy/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-0f766e.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI%20v1-0d9488.svg)](https://fastapi.tiangolo.com/)
[![Compliance](https://img.shields.io/badge/Privacy-GDPR%20%26%20India%20DPDP-15803d.svg)](docs/07-trust-privacy-and-risk-mitigation.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Know What You Buy (KWYB)** is an evidence-based consumer health and product transparency platform that lets shoppers scan a barcode (EAN/UPC) or upload a label photo to instantly understand what is inside **packaged foods, cosmetics, and household products**.

Instead of fear-mongering or opaque black-box ratings, KWYB translates technical chemical, INCI, and E-number/INS ingredient lists into calm, plain-language guidance—explicitly distinguishing **intrinsic hazard** from **real-world risk at typical exposure**, citing primary authorities (**FDA, EFSA, WHO/JECFA, EU CosIng, EWG Skin Deep, Codex Alimentarius, FSSAI India, PubChem**), and personalizing alerts for allergies, diabetes, hypertension, pregnancy, dietary preferences, and family profiles.

---

## Key Capabilities Across 3 Delivery Phases

### Phase 1 — Core Transparency MVP (`v0.1.0-mvp`)
- **Multi-Standard Barcode Scanner & Lookup:** EAN-8, EAN-13, UPC-A, and GTIN-14 checksum validation, fast offline cache (<50ms), and Open Food Facts / Open Beauty Facts / Open Products Facts federation (<3s SLA).
- **Label Photo OCR & Repair Pipeline:** Computer-vision preprocessing telemetry (deskew, glare removal, denoising, CLAHE contrast), ingredient section isolation (stripping nutrition tables & marketing copy), multilingual header support, fuzzy chemical-name repair (e.g., `S0dium Benz0ate (E2ll)` → `Sodium Benzoate (E211)`), confidence scoring, and a manual correction workflow (<8s SLA).
- **Ingredient Normalization Engine:** Maps synonyms, trade names, INCI cosmetic names, E-numbers/INS codes, and CAS numbers to canonical entries; recursively parses nested parenthetical lists and percentages; weights impact by descending-order-by-weight rank.
- **Curated, Expert-Versioned Knowledge Base:** Plain-language summaries, functional roles, 3-tier evidence grading (`strong` / `moderate` / `limited`), dose context, hazard-vs-exposure clarity, and agency citations.
- **Transparent Health Scoring:** Documented 0–100 score and Traffic-Light grade (`A–E`, Green/Amber/Red) inspired by Nutri-Score & NOVA for foods, plus domain-calibrated models for cosmetics and household products—tap any factor to inspect citations.
- **Accessible Mobile-First PWA:** High-contrast toggle, Web Speech **Text-to-Speech** voice verdicts, offline Service Worker caching, and multilingual UI (**English, हिन्दी Hindi, தமிழ் Tamil, ಕನ್ನಡ Kannada, বাংলা Bengali**).

### Phase 2 — Personalization, Alternatives & Community (`v0.2.0-personalization`)
- **Personalization & Family Mode:** Separate profiles for adults, children, elderly relatives, and expectant mothers covering allergies (Major 9 + fragrance/sulfites), diets (`vegan`, `vegetarian`, `halal`, `gluten-free`), chronic conditions (`diabetes`, `hypertension`, `celiac`, `eczema`, `asthma`), pregnancy/lactation, and skin type.
- **100% Non-Sponsored Safer Alternatives:** Same-category healthier swaps filtered by profile compatibility, price delta, and regional availability.
- **Side-by-Side Comparison Mode** & **Product Not Found Crowdsourcing** (front, back, barcode photo submission + moderation queue + error reporting channel).
- **Official Agency Recall & Regulatory Change Feed:** Live notices modeled on **FSSAI, FDA, EU SCCS, and CPSC**.
- **Privacy by Design:** Explicit GDPR & India DPDP Act 2023 consent logging, on-device processing option, AES-256-GCM health profile encryption, and one-tap Right to Erasure.

### Phase 3 — Grounded RAG, Cumulative Exposure & Ecosystem (`v0.3.0-intelligence` / `v1.0.0`)
- **Evidence-Grounded RAG Assistant:** Conversational Q&A strictly retrieved from the verified Knowledge Base with mandatory citations, uncertainty disclosures, refusal on ungrounded queries, and medical disclaimers.
- **Pantry & Cosmetic Shelf Cumulative Exposure:** Estimates aggregate daily sugar, sodium, caffeine, and repeated additive intake against personalized WHO/EFSA caps, plus **cross-product ingredient interaction alerts** (e.g., `Retinol + Glycolic Acid / Salicylic Acid`, `Sodium Benzoate + Vitamin C`, `Chlorine Bleach + Ammonia / Citric Acid`).
- **Greenwashing & Misleading Claims Detector:** Audits front-of-pack claims (`"Natural"`, `"Sugar-Free"`, `"No Preservatives"`, `"Paraben-Free"`, `"Hypoallergenic"`, `"Reef-Safe"`, `"Zero Cholesterol"`) against normalized ingredients and nutrition facts.
- **Sustainability & Ethical Indicators:** Palm oil/RSPO, microplastics, cruelty-free, biodegradability, and carbon footprint tiers.
- **E-Commerce Browser Extension (MV3)** & **B2B Transparency API** (`/api/v1/b2b/score`) for retailers, NGOs, and researchers.

---

## System Architecture Overview

```mermaid
flowchart LR
    UI["Mobile-First PWA /<br/>React Native / Extension"] --> API["FastAPI REST API v1<br/>& Offline Cache"]
    API --> BC["Barcode Lookup<br/>(EAN/UPC + Open Facts)"]
    API --> OCR["OCR & Fuzzy Repair<br/>(Section Isolation + NER)"]
    BC & OCR --> NORM["Normalization Engine<br/>(CAS / E-Num / INCI / Nested)"]
    NORM --> RISK["Risk, Allergen &<br/>Interaction Engine"]
    NORM --> SCORE["Transparent Scoring<br/>(Food / Cosmetics / Household)"]
    NORM --> CLAIMS["Greenwashing<br/>Claims Detector"]
    RISK & SCORE --> PERS["Family Personalization<br/>& Non-Sponsored Swaps"]
    API --> RAG["Grounded RAG Assistant<br/>(Strict KB Citations)"]
    NORM & RISK & RAG --> DB["Curated Knowledge Base<br/>PostgreSQL + pgvector + ES"]
```

---

## Quick Start

### Option 1: Zero-Dependency Instant Run (Python 3.11+ Stdlib)
Run the full REST API + interactive Mobile-First PWA immediately with zero `pip install` required:

```bash
python3 backend/run_server.py
```
Then open **[http://127.0.0.1:8000](http://127.0.0.1:8000)** in your browser.

### Option 2: FastAPI + Uvicorn (Full ASGI + Interactive `/docs` OpenAPI UI)
```bash
pip install -r backend/requirements.txt
cd backend
uvicorn app.main:app --reload --port 8000
```
- Web App: `http://127.0.0.1:8000`
- Swagger / OpenAPI Docs: `http://127.0.0.1:8000/docs`

### Option 3: Full Production Stack via Docker Compose
```bash
docker compose up --build
```
Starts FastAPI, PostgreSQL 16 + `pgvector` (auto-initialized from `database/schema.sql`), Redis 7, and Elasticsearch 8.

### Run Automated Verification & Accuracy Tests
```bash
python3 -m unittest discover -s tests -v
```

---

## Repository Structure

```text
Know_What_You_Buy/
├── backend/
│   ├── app/
│   │   ├── data/               # Curated versioned KB, product catalog, FSSAI/FDA/CPSC recalls
│   │   ├── models/             # Domain dataclasses & enums
│   │   ├── services/           # Barcode, OCR, Normalization, Risk, Scoring, Personalization,
│   │   │                       # Alternatives, Claims Detector, Shelf Exposure, RAG, Crowdsourcing
│   │   └── main.py             # FastAPI REST API v1 application
│   ├── run_server.py           # Zero-dependency stdlib HTTP server for instant local demo
│   ├── requirements.txt        # Python dependencies
│   └── Dockerfile
├── frontend/                   # Mobile-first PWA (Scanner, OCR Repair, Family Mode, RAG, TTS, i18n)
├── browser-extension/          # Manifest V3 e-commerce inline product scorer prototype
├── database/
│   ├── schema.sql              # PostgreSQL 16 + pgvector + AES-encrypted health profile schema
│   └── elasticsearch_mappings.json
├── docs/
│   ├── 01-phased-roadmap.md
│   ├── 02-architecture.md
│   ├── 03-data-schemas.md
│   ├── 04-api-specification.md
│   ├── openapi.yaml
│   ├── 05-user-flows-and-wireframes.md
│   ├── 06-scoring-and-evaluation-plan.md
│   ├── 07-trust-privacy-and-risk-mitigation.md
│   └── 08-go-to-market-strategy.md
├── tests/                      # Comprehensive unit, integration, OCR, RAG & compliance tests
├── docker-compose.yml
└── .github/workflows/ci.yml
```

---

## Trust, Non-Alarmism & Privacy Commitments

- **Informational Only:** Every screen and RAG response displays a clear medical disclaimer stating KWYB is not a substitute for professional medical, dermatological, or nutritional advice.
- **Zero Sponsored Bias:** Scores and healthier alternatives cannot be purchased or boosted by brands.
- **GDPR & India DPDP Act 2023 Ready:** Explicit health-data consent, pseudonymization, application-layer AES-256-GCM encryption, optional on-device-only mode, and one-tap Right to Erasure (`DELETE /api/v1/privacy/erase/{user_id}`).

---

## Contributing & Security

- Read [CONTRIBUTING.md](CONTRIBUTING.md) to add verified ingredient monographs (authoritative citations required).
- Read [SECURITY.md](SECURITY.md) for responsible disclosure of security or privacy vulnerabilities.
- Released under the [MIT License](LICENSE).
