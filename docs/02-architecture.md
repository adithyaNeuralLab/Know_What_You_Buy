# System Architecture — Know What You Buy

## 1. High-Level Platform Architecture

```mermaid
flowchart TB
    subgraph Clients["Client Layer (Mobile-First, Offline-Capable)"]
        MOB["React Native / Flutter App<br/>& Mobile-First PWA"]
        EXT["Browser Extension (MV3)<br/>E-Commerce Inline Scorer"]
        B2B["Retailer / NGO / Researcher<br/>B2B API Clients"]
    end

    subgraph Edge["Edge & API Gateway"]
        GW["API Gateway / WAF / TLS 1.3<br/>Rate Limiting & Auth"]
        CACHE["Redis Cluster<br/>Barcode & Score Cache (<50ms)"]
    end

    subgraph Core["FastAPI Microservices / Modular Backend"]
        BC["Barcode Lookup Service<br/>EAN/UPC Checksum + Open Facts Adapters"]
        OCR["OCR & Ingredient NER Pipeline<br/>OpenCV -> PaddleOCR/Tesseract -> Transformer NER -> Fuzzy Repair"]
        NORM["Ingredient Normalization Engine<br/>Synonyms / INCI / E-Numbers / CAS / Nested Tree"]
        RISK["Risk, Allergen & Interaction Engine<br/>Hazard vs Exposure + Jurisdiction Rules"]
        SCORE["Transparent Scoring Engine<br/>Nutri-Score/NOVA + Cosmetics + Household"]
        PERS["Personalization & Family Mode<br/>Encrypted Health Profiles + Claims Detector + Alternatives"]
        RAG["Grounded RAG Assistant<br/>Strict KB Retrieval + Citation Guardrails"]
        CROWD["Crowdsourcing & Recalls Service<br/>Moderation Queue + FSSAI/FDA/CPSC Feeds"]
    end

    subgraph Data["Polyglot Data & Knowledge Stores"]
        PG["PostgreSQL 16 + pgvector<br/>Products, Versioned KB, Embeddings, Encrypted Profiles"]
        ES["Elasticsearch 8<br/>Fuzzy Chemical & Product Search"]
        GRAPH["Ingredient Relationship Graph<br/>Synonyms, Derivations & Interaction Edges"]
        OBJ["Encrypted Object Storage<br/>Crowdsourced Label Photos"]
    end

    subgraph External["Authoritative External Sources"]
        OFF["Open Food / Beauty / Products Facts"]
        REG["FDA / EFSA / WHO-JECFA / EU CosIng<br/>FSSAI / Codex / PubChem / CPSC"]
    end

    MOB & EXT & B2B --> GW
    GW --> CACHE
    GW --> BC & OCR & PERS & RAG & CROWD
    BC --> CACHE
    BC --> OFF
    OCR --> NORM
    BC --> NORM
    NORM --> ES & PG
    NORM --> RISK & SCORE
    RISK --> GRAPH & PG
    SCORE --> PG
    PERS --> RISK & SCORE
    RAG --> PG
    CROWD --> OBJ & PG & REG
    REG -. "Expert-Reviewed Ingestion" .-> PG
```

---

## 2. OCR & Ingredient Normalization Pipeline (< 8s SLA Budget)

```mermaid
flowchart LR
    IMG["Label Photo Upload<br/>(Phone Camera)"] --> PRE["1. CV Preprocessing (~600ms)<br/>Deskew + Glare Inpaint +<br/>Bilateral Denoise + CLAHE"]
    PRE --> GATE{"Quality Gate<br/>Sharpness >= 60?"}
    GATE -- No --> RETAKE["Graceful Degradation:<br/>Retake Tip or Manual Edit"]
    GATE -- Yes --> EXT["2. Multilingual OCR (~1.8s)<br/>PaddleOCR / Tesseract / Cloud Vision"]
    EXT --> ISO["3. Section Isolation (~150ms)<br/>Strip Nutrition Tables & Marketing Copy"]
    ISO --> NER["4. Chemical NER & Fuzzy Repair (~450ms)<br/>Regex Char Fix + RapidFuzz / Transformer NER"]
    NER --> CONF{"Confidence >= 0.85?"}
    CONF -- No --> EDIT["Manual Correction Screen<br/>(Highlighted Uncertain Tokens)"]
    CONF -- Yes --> NORM["5. Canonical Normalization (~120ms)<br/>CAS / E-Number / INCI / Nested Tree"]
    EDIT --> NORM
    NORM --> VERDICT["6. Risk, Score & Personalization (~200ms)"]
```

**End-to-End Latency Budgets:**
- **Barcode Lookup (Cached / Local DB):** `<= 150 ms` (SLA target `< 3,000 ms`)
- **Barcode Lookup (Open Facts Cold Miss):** `<= 2,200 ms` with 1.8s remote timeout & circuit breaker (SLA target `< 3,000 ms`)
- **Label Photo OCR to Result:** `~3,300 ms` typical, `<= 7,500 ms` p95 (SLA target `< 8,000 ms`)

---

## 3. Grounded RAG Assistant Architecture (Zero-Hallucination Design)

```mermaid
sequenceDiagram
    actor User
    participant API as RAG Service
    participant Ret as Hybrid Retriever (pgvector + BM25)
    participant KB as Expert-Reviewed KB (Versioned)
    participant Guard as Citation & Policy Guardrail

    User->>API: "Is this serum safe during pregnancy?" (product_id)
    API->>Ret: Embed query + inject product canonical_ids
    Ret->>KB: Fetch top-K monographs + condition_flags["pregnancy"]
    KB-->>Ret: Retinol (AVOID), Butylparaben (PRECAUTION), Citations
    Ret-->>API: Verified evidence snippets only
    alt Sufficient KB Evidence Found
        API->>Guard: Synthesize answer strictly from retrieved snippets
        Guard->>Guard: Verify every claim maps to citation + evidence grade + disclaimer
        Guard-->>User: Grounded answer + Citations + Uncertainty Note + Medical Disclaimer
    else Insufficient Evidence
        Guard-->>User: Explicit refusal to speculate + consult clinician referral
    end
```

---

## 4. Offline-First & Scalability Design

- **Offline Mode:** Top 10,000 regional barcodes + compact ingredient KB snapshot synced to on-device SQLite (mobile) and Service Worker / IndexedDB (PWA). Recent user scans are cached locally for instant in-store retrieval with zero cellular reception.
- **Horizontal Scaling:** Stateless FastAPI pods behind Kubernetes HPA; OCR workers isolated on GPU/CPU autoscaling node pools via async queues; Redis cluster absorbs 85%+ of repeat barcode traffic.
- **Privacy Boundary:** Sensitive health profiles (conditions, pregnancy, allergies) are optionally processed **on-device only** or stored as application-layer AES-256-GCM encrypted blobs separated from identity tables.
