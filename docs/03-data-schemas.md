# Data Schemas & Storage Design

The production PostgreSQL + pgvector DDL lives in [database/schema.sql](file:///run/media/adithya-m/New%20Volume/GITHUB/Git_Updates/Know_What_You_Buy/database/schema.sql) and Elasticsearch fuzzy mappings in [database/elasticsearch_mappings.json](file:///run/media/adithya-m/New%20Volume/GITHUB/Git_Updates/Know_What_You_Buy/database/elasticsearch_mappings.json).

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    INGREDIENTS_KB ||--o{ INGREDIENT_SYNONYMS : "mapped_from"
    INGREDIENTS_KB ||--o{ INGREDIENT_INTERACTIONS : "interacts_with"
    INGREDIENTS_KB ||--o{ KB_AUDIT_LOG : "audited_by"
    USER_ACCOUNTS ||--o{ FAMILY_PROFILES : "owns"
    USER_ACCOUNTS ||--o{ USER_SHELF_ITEMS : "saves"
    FAMILY_PROFILES ||--o{ USER_SHELF_ITEMS : "tracks_for"
    PRODUCTS ||--o{ USER_SHELF_ITEMS : "referenced_in"
    PRODUCTS ||--o{ CROWDSOURCE_SUBMISSIONS : "enriched_by"

    INGREDIENTS_KB {
        varchar canonical_id PK
        text canonical_name
        varchar category
        varchar cas_number
        varchar e_number
        text inci_name
        varchar evidence_level
        smallint base_risk_penalty
        smallint nova_marker
        jsonb regulatory_statuses
        jsonb citations
        vector rag_embedding
        varchar kb_version
    }

    PRODUCTS {
        uuid product_id PK
        varchar barcode UK
        text name
        text brand
        varchar category
        varchar sub_category
        text ingredients_raw
        jsonb ingredients_parsed
        jsonb front_of_pack_claims
        jsonb nutrition_facts
        jsonb sustainability_meta
        numeric price_inr
    }

    USER_ACCOUNTS {
        uuid user_id PK
        char pseudonym_hash UK
        boolean consent_health_data
        boolean on_device_only
    }

    FAMILY_PROFILES {
        uuid profile_id PK
        uuid user_id FK
        text display_name
        varchar jurisdiction
        varchar age_group
        bytea encrypted_health_blob
    }

    REGULATORY_NOTICES {
        varchar notice_id PK
        varchar agency
        varchar jurisdiction
        varchar notice_type
        varchar severity
        text title
        date published_at
    }
```

## 2. Polyglot Persistence Strategy

| Store | Purpose | Key Design Decisions |
|---|---|---|
| **PostgreSQL 16 + pgvector** | Source of truth for versioned Knowledge Base, normalized products, encrypted family profiles, recalls, crowdsourcing moderation, and vector embeddings for RAG. | `JSONB` for flexible jurisdiction statuses and citations; `VECTOR(768)` IVFFlat index for hybrid RAG retrieval; `BYTEA` AES-256-GCM encrypted health profile blobs. |
| **Elasticsearch 8** | Sub-50ms fuzzy ingredient spelling repair (`edge_ngram` + `asciifolding` + Levenshtein fuzziness) and product text search. | Synced asynchronously via change-data-capture (CDC) from PostgreSQL. |
| **Graph Layer (Relational Edge Table / Neo4j)** | Models ingredient derivations (`Milk -> Casein -> Sodium Caseinate`), functional families (`Parabens`), and cross-product interactions (`Retinol <-> Glycolic Acid`, `Bleach <-> Ammonia`). | Enables instant multi-hop allergen derivation and cosmetic/household routine conflict checks. |
| **Redis 7** | Hot barcode lookup cache (TTL 24h), rate-limiting counters for B2B API keys, and Open Facts circuit-breaker state. | Keeps p95 barcode latency well below 300ms. |
| **On-Device SQLite / IndexedDB** | Offline cache of top regional barcodes, recent scan history, and optional on-device-only health profiles. | Enables zero-network in-store scanning and strict privacy minimization. |
