# Know What You Buy (KWYB) — Consumer Health & Product Transparency Platform

[![CI Status](https://github.com/adithyaNeuralLab/Know_What_You_Buy/actions/workflows/ci.yml/badge.svg)](https://github.com/adithyaNeuralLab/Know_What_You_Buy/actions/workflows/ci.yml)
[![Version](https://img.shields.io/badge/Release-v2.0.0-0f766e.svg)](https://github.com/adithyaNeuralLab/Know_What_You_Buy/releases)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-0d9488.svg)](https://www.python.org/)
[![Open-Source Tested](https://img.shields.io/badge/Open--Source%20Accuracy-85.7%25%20NOVA%20%7C%20100%25%20Allergen%20Precision-15803d.svg)](benchmarks/ACCURACY_REPORT.md)
[![Compliance](https://img.shields.io/badge/Privacy-GDPR%20%26%20India%20DPDP-1d4ed8.svg)](docs/07-trust-privacy-and-risk-mitigation.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Know What You Buy (KWYB)** is an evidence-based consumer health, authenticity, and product transparency platform powered by the unified **KWYB Intelligence Engine v2.0**. Users scan a barcode (EAN/UPC), upload a label photo (OCR), or run barcode-free visual search to instantly understand what is inside **packaged foods, beverages, cosmetics, personal care, baby care, and household products**.

Instead of fear-mongering or black-box ratings, KWYB translates dense technical chemical, INCI, and E-number/INS ingredient lists into calm, plain-language guidance—explicitly distinguishing **intrinsic hazard** from **risk at typical exposure**, citing authoritative agencies (**WHO, ICMR-NIN, FSSAI, BIS, FDA, EFSA, JECFA, EU CosIng, EWG Skin Deep, Codex Alimentarius, PubChem, PubMed/OpenAlex**), and quantifying uncertainty with **Explainable AI confidence intervals**.

---

## Verified Accuracy on Real Open-Source Datasets

Benchmarked directly against **59 real products** fetched from **Open Food Facts**, **Open Beauty Facts**, and **Open Products Facts**, plus **OpenAlex** scholarly metadata (see full analysis in [benchmarks/ACCURACY_REPORT.md](benchmarks/ACCURACY_REPORT.md)):

| Metric | v1.0 Baseline | v2.0 Tuned (Current) | Improvement |
|---|---:|---:|---:|
| **Ingredient Normalization Coverage** (545 real multilingual tokens) | 23.09% | **66.61%** | **+43.52 pp** |
| **Allergen Detection Precision** (vs. Open Food Facts ground truth) | 92.31% | **100.00%** *(0 FP)* | **+7.69 pp** |
| **Allergen Detection F1 Score** | 46.15% | **88.57%** *(96.9% recall on clean labels)* | **+42.42 pp** |
| **NOVA Processing Classification Exact Accuracy** | 40.00% | **85.71%** *(88.57% within ±1)* | **+45.71 pp** |
| **Nutri-Score Rank Concordance (Spearman $\rho$)** | 0.718 | **0.833** *(86.11% within ±1 grade)* | **+0.115** |
| **OCR Noisy-Label Canonical Recovery** | 100.00% | **100.00%** | Maintained |
| **End-to-End Analysis Latency (Mean / p95)** | 2.89ms / 7.27ms | **27.38ms / 70.98ms** | Far below 3,000ms SLA |

---

## Unified KWYB Intelligence Engine v2.0 Capabilities

### 1. Core Transparency & Scanning (Phase 1 — `v0.1.0-mvp`)
- **Multi-Standard Barcode Lookup & Offline Cache:** EAN-8, EAN-13, UPC-A, GTIN-14 checksum validation + Open Food/Beauty/Products Facts federation.
- **OCR Preprocessing & Chemical Repair:** Deskew, glare removal, denoising, CLAHE telemetry, multilingual section isolation, chemical-ion-safe fuzzy repair (`sulfate` ≠ `sulfite`), confidence scoring, and manual correction flow.
- **Canonical Normalization & Curated Knowledge Base:** Maps synonyms, trade names, INCI names, E-numbers/INS codes, CAS numbers, nested parenthetical lists, and `"May contain"` trace separation across 40+ expert-cited ingredient families.
- **Documented NOVA Food Processing Classifier (`nova_classifier.py`)** & **Transparent 0–100 Health Scoring** (Nutri-Score/NOVA hybrid for foods; EU CosIng/SCCS for cosmetics; GHS/EPA Safer Choice for household).

### 2. Personalization, Alternatives & Community Verification (Phase 2 — `v0.2.0-personalization`)
- **User & Smart Family Shopping Profiles (`family_shopping.py`):** Evaluates single items or entire household shopping lists simultaneously across adults, infants/children, pregnant/lactating members, elderly relatives, allergies, diets (`vegan`, `vegetarian`, `halal`, `gluten-free`), chronic conditions (`diabetes`, `hypertension`, `celiac`, `eczema`, `asthma`), and skin types.
- **Non-Sponsored Substitution Engine (`substitution_engine.py`):** Both **ingredient-level** formulation swaps and **product-level** budget-aware compatible alternatives.
- **Community Correction & Verification System (`community_verification.py`):** Photo-backed edits, contributor reputation scoring, immutable revision history, and confidence-based auto/expert moderation.
- **Official Recalls & Product Safety Timeline (`safety_timeline.py`):** Chronological regulatory warnings, bans, and agency recalls (FSSAI, FDA, EU SCCS, CPSC).

### 3. Unified KWYB Intelligence Suite (`v2.0.0`)
- **AI Product Authenticity & Label Verification (`authenticity_verifier.py`):** Detects counterfeit, tampered, expired, and cloned-QR products via GS1 prefixes, 14-digit FSSAI Central/State license validation, date chronology checks, recalled-batch matching, and visual packaging fingerprint comparison.
- **Intelligent Nutrition Intelligence (`nutrition_intelligence.py`):** Extracts calories, protein, carbs, fats, trans fats, added sugars, sodium, cholesterol, fiber, vitamins, and minerals and benchmarks % Daily Value against **WHO**, **ICMR-NIN (Indian RDA)**, and **FSSAI** guidelines.
- **Personalized Daily Consumption Tracker (`daily_consumption_tracker.py`):** Tracks actual consumed portions across scanned items with body-weight-adjusted **ADI (mg/kg bw/day)** tracking for preservatives, artificial sweeteners, caffeine, hidden sugar, sodium, and saturated fat.
- **AI Portion-Size Estimator (`portion_estimator.py`):** Converts Indian household measures (`katori_small`, `katori_medium`, `bowl_cereal`, `biscuit_piece`, `glass_200ml`) or visual pack fraction into exact consumed nutrition.
- **Smart Shopping Cart & Basket Nutrition Adequacy Analyzer (`shopping_cart_analyzer.py`):** Scores whole-basket nutritional balance, flags duplicate additives across cart items, and recommends healthier swaps within a target `budget_inr`.
- **Advanced Ingredient Relationship Graph (`ingredient_graph.py`):** Typed graph linking ingredients, functional roles, regulatory limits, interactions, safer substitutes, health conditions, and citations.
- **Formulation Change, Shrinkflation & Price Intelligence (`formulation_tracker.py`, `price_intelligence.py`):** Detects silent recipe swaps, pack-size shrinkflation, unit-price per 100g/ml spikes, and inflated-MRP fake discounts.
- **Scientifically Grounded Child-Safety Assessment (`child_safety.py`):** Pediatric age-band (`0-12m`, `1-3y`, `4-8y`, `9-12y`) checks for infant honey botulism, choking hazards, caffeine, added sugar, and EU-restricted baby cosmetic ingredients.
- **Regional Product Intelligence & Indian Homemade / Restaurant Comparator (`regional_intelligence.py`, `meal_comparator.py`):** State-wise Indian FMCG availability, brand comparisons, and packaged vs. Indian homemade/restaurant comparisons.
- **Scientific Evidence Explorer (`evidence_explorer.py`) & Misinformation Fact-Checker (`misinformation_detector.py`):** Retrieves peer-reviewed literature (PubMed, Crossref, OpenAlex, Semantic Scholar) with study design, sample size, and limitations; calmly debunks viral ingredient myths.
- **Explainable AI (XAI) Dashboard (`explainable_ai.py`):** Additive pillar attributions, **95% confidence intervals**, and explicit missing-data **uncertainty indicators**.
- **Barcode-Free Visual Product Search (`visual_search.py`), Regional Indian Label Translator (`label_translator.py`), & Multilingual Voice Shopping Assistant (`voice_assistant.py`):** Supports English, Hindi (`हिन्दी`), Tamil (`தமிழ்`), Kannada (`ಕನ್ನಡ`), Bengali (`বাংলা`), Marathi (`मराठी`), and Telugu (`తెలుగు`), plus Large-Text & High-Contrast Accessibility Mode.
- **Supply-Chain Transparency (`supply_chain.py`), Sustainability Footprint (`sustainability_analyzer.py`), Regulatory Compliance Checker (`regulatory_compliance.py`), Offline-First Regional Sync, Public Brand Transparency Leaderboard, & Research Analytics Dashboard (`ecosystem_analytics.py`).**
- **Grounded RAG Assistant (`rag_assistant.py`), Greenwashing Claims Detector (`claims_detector.py`), E-Commerce Browser Extension (MV3), & B2B/Researcher REST APIs.**

---

## Quick Start

### 1. Instant Zero-Dependency Local Demo (API v1 + Intelligence Engine v2 + PWA)
```bash
python3 backend/run_server.py
```
Open **[http://127.0.0.1:8000](http://127.0.0.1:8000)** in your browser.

### 2. Full FastAPI + Uvicorn ASGI Server (with OpenAPI `/docs`)
```bash
pip install -r backend/requirements.txt
cd backend
uvicorn app.main:app --reload --port 8000
```

### 3. Full Production Stack (Docker Compose)
```bash
docker compose up --build
```
Starts FastAPI, PostgreSQL 16 + `pgvector`, Redis 7, and Elasticsearch 8.

### 4. Run Modular Multi-File Test Suite & Open-Source Accuracy Benchmark
```bash
# Run all 35 automated tests across 7 modular test files
python3 -m unittest discover -s tests -v

# Run standalone open-source accuracy evaluator (Open Food/Beauty/Products Facts)
python3 benchmarks/evaluate_accuracy.py
```

---

## Modular Repository Structure

```text
Know_What_You_Buy/
├── backend/
│   ├── app/
│   │   ├── data/                   # Curated KB + Extended Open-Facts KB, Catalog, Recalls
│   │   ├── models/                 # Domain schemas & enums
│   │   ├── services/               # Core MVP/Phase 2/3 engines (Barcode, OCR, Normalization, Risk,
│   │   │   │                       # Scoring, Personalization, Alternatives, Claims, Shelf, RAG)
│   │   │   └── intelligence/       # 18+ KWYB Intelligence Engine v2 modules:
│   │   │                           # authenticity_verifier, nutrition_intelligence, nova_classifier,
│   │   │                           # daily_consumption_tracker, ingredient_graph, formulation_tracker,
│   │   │                           # label_translator, expiry_batch_tracker, regional_intelligence,
│   │   │                           # child_safety, shopping_cart_analyzer, supply_chain, portion_estimator,
│   │   │                           # meal_comparator, evidence_explorer, regulatory_compliance,
│   │   │                           # safety_timeline, community_verification, misinformation_detector,
│   │   │                           # explainable_ai, substitution_engine, visual_search, voice_assistant,
│   │   │                           # price_intelligence, sustainability_analyzer, family_shopping,
│   │   │                           # ecosystem_analytics, kwyb_intelligence_engine
│   │   ├── api_v2_routes.py        # FastAPI /api/v2/intelligence/* router
│   │   └── main.py                 # FastAPI ASGI entry point
│   ├── run_server.py               # Zero-dependency HTTP server (v1 + v2 APIs + PWA)
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                       # Mobile-first PWA (Scanner, OCR, Family Mode, Intelligence Hub, TTS, A+)
├── browser-extension/              # Manifest V3 e-commerce inline scorer
├── benchmarks/
│   ├── fetch_open_source_data.py   # Live Open Food/Beauty/Products Facts & OpenAlex fetcher
│   ├── evaluate_accuracy.py        # Automated accuracy, concordance & latency benchmark script
│   ├── open_source_dataset.json    # Reproducible 59-product open-source snapshot + OpenAlex papers
│   └── ACCURACY_REPORT.md          # Detailed Before vs. After accuracy evaluation report
├── tests/                          # 7 modular automated test suites (35 test cases)
│   ├── test_01_barcode_ocr_normalization.py
│   ├── test_02_scoring_risk_personalization.py
│   ├── test_03_authenticity_expiry_compliance.py
│   ├── test_04_nutrition_cart_consumption.py
│   ├── test_05_graph_evidence_rag_misinfo.py
│   ├── test_06_community_ecosystem_xai_api.py
│   └── test_07_open_source_accuracy_benchmark.py
├── database/                       # PostgreSQL 16 + pgvector schema & Elasticsearch fuzzy mappings
├── docs/                           # Roadmap, Architecture, Schemas, OpenAPI, Wireframes, Eval, Trust, GTM
├── docker-compose.yml
└── .github/workflows/ci.yml
```

---

## Key API Endpoints

| Endpoint | Description |
|---|---|
| `POST /api/v1/scan/barcode` | Validate EAN/UPC barcode & run core transparency analysis |
| `POST /api/v1/scan/ocr` | Run OCR section isolation, fuzzy chemical repair, confidence gate & scoring |
| `POST /api/v2/intelligence/analyze` | **Unified KWYB Intelligence Engine v2.0** (XAI CI, Authenticity, Compliance, NOVA, WHO/ICMR-NIN Nutrition, Child Safety, Graph, Supply Chain, Sustainability, Price, Timeline, Translation, Evidence) |
| `POST /api/v2/intelligence/authenticity/verify` | Counterfeit, FSSAI 14-digit license, batch recall, cloned-QR & visual fingerprint verification |
| `POST /api/v2/intelligence/cart/analyze` | Smart shopping cart health, duplicate additives, nutrition adequacy & budget swaps |
| `POST /api/v2/intelligence/family/shopping-list` | Multi-member household shopping-list compatibility matrix |
| `POST /api/v2/intelligence/intake/daily` | Personalized daily consumption tracker with body-weight ADI limits |
| `POST /api/v2/intelligence/formulation/diff` | Reformulation & shrinkflation detector |
| `GET  /api/v2/intelligence/graph` | Ingredient relationship graph (nodes & typed edges) |
| `GET  /api/v2/intelligence/evidence?q=...` | Peer-reviewed scientific evidence explorer (PubMed/OpenAlex/Crossref) |
| `POST /api/v2/intelligence/misinformation/check` | Viral social-media ingredient myth fact-checker |
| `POST /api/v2/intelligence/visual-search` | Barcode-free visual product identification |
| `POST /api/v2/intelligence/voice/ask` | Multilingual voice shopping assistant |
| `GET  /api/v2/intelligence/leaderboard` | Public Brand Transparency Leaderboard (disclosure & compliance ranked) |
| `GET  /api/v2/intelligence/research/analytics` | Additive prevalence, NOVA & nutrition research analytics |
| `GET  /api/v2/intelligence/offline-sync` | Offline-first regional product & recall sync bundle |

---

## Trust, Privacy & License

- **Medical Disclaimer:** Informational and educational only; never a substitute for professional medical, dermatological, or nutritional advice.
- **Zero Sponsored Bias:** Scores, leaderboards, and healthier swaps cannot be purchased by brands.
- **GDPR & India DPDP Act 2023 Ready:** Explicit consent logging, pseudonymized storage, AES-256-GCM encryption, on-device-only mode, and one-tap Right to Erasure (`DELETE /api/v1/privacy/erase/{user_id}`).
- Released under the [MIT License](LICENSE). See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).
