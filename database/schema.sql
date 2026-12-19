-- Know What You Buy — PostgreSQL 16 + pgvector Production Schema
-- Supports GDPR & India DPDP Act 2023 compliance (pseudonymization, encryption, erasure)

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";

-- 1. Versioned, Expert-Reviewed Ingredient Knowledge Base
CREATE TABLE ingredients_kb (
    canonical_id            VARCHAR(64) PRIMARY KEY,
    canonical_name          TEXT NOT NULL,
    category                VARCHAR(24) NOT NULL CHECK (category IN ('food', 'cosmetics', 'household', 'multi')),
    function_role           TEXT NOT NULL,
    cas_number              VARCHAR(32),
    e_number                VARCHAR(16),
    inci_name               TEXT,
    plain_language_summary  TEXT NOT NULL,
    why_it_matters          TEXT NOT NULL,
    hazard_vs_exposure_note TEXT NOT NULL,
    evidence_level          VARCHAR(16) NOT NULL CHECK (evidence_level IN ('strong', 'moderate', 'limited')),
    dose_context            TEXT NOT NULL,
    base_risk_penalty       SMALLINT NOT NULL DEFAULT 0,
    nova_marker             SMALLINT NOT NULL DEFAULT 1 CHECK (nova_marker BETWEEN 1 AND 4),
    allergen_groups         TEXT[] NOT NULL DEFAULT '{}',
    dietary_exclusions      TEXT[] NOT NULL DEFAULT '{}',
    condition_flags         JSONB NOT NULL DEFAULT '{}',
    risk_tags               TEXT[] NOT NULL DEFAULT '{}',
    sustainability_flags    TEXT[] NOT NULL DEFAULT '{}',
    regulatory_statuses     JSONB NOT NULL DEFAULT '[]',
    citations               JSONB NOT NULL DEFAULT '[]',
    kb_version              VARCHAR(24) NOT NULL,
    reviewed_by             TEXT NOT NULL,
    last_reviewed_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    rag_embedding           VECTOR(768)
);

CREATE INDEX idx_ingredients_cas ON ingredients_kb (cas_number);
CREATE INDEX idx_ingredients_enumber ON ingredients_kb (e_number);
CREATE INDEX idx_ingredients_inci ON ingredients_kb (LOWER(inci_name));
CREATE INDEX idx_ingredients_rag_vec ON ingredients_kb USING ivfflat (rag_embedding vector_cosine_ops) WITH (lists = 100);

-- 2. Synonym / Trade-Name Normalization Lookup Table
CREATE TABLE ingredient_synonyms (
    synonym_id      BIGSERIAL PRIMARY KEY,
    canonical_id    VARCHAR(64) NOT NULL REFERENCES ingredients_kb(canonical_id) ON DELETE CASCADE,
    alias_text      TEXT NOT NULL,
    alias_type      VARCHAR(24) NOT NULL CHECK (alias_type IN ('synonym', 'trade_name', 'inci', 'e_number', 'ins_code', 'regional')),
    language_code   VARCHAR(10) NOT NULL DEFAULT 'en'
);
CREATE INDEX idx_synonym_alias_lower ON ingredient_synonyms (LOWER(alias_text));

-- 3. Ingredient Interaction Graph Edges
CREATE TABLE ingredient_interactions (
    interaction_id      VARCHAR(64) PRIMARY KEY,
    ingredient_a        VARCHAR(64) NOT NULL REFERENCES ingredients_kb(canonical_id),
    ingredient_b        VARCHAR(64) NOT NULL REFERENCES ingredients_kb(canonical_id),
    domain              VARCHAR(24) NOT NULL,
    severity            VARCHAR(16) NOT NULL CHECK (severity IN ('low', 'moderate', 'high', 'critical')),
    title               TEXT NOT NULL,
    hazard_summary      TEXT NOT NULL,
    exposure_guidance   TEXT NOT NULL,
    evidence_level      VARCHAR(16) NOT NULL,
    source_citation     TEXT NOT NULL
);

-- 4. Product Catalog (Merged Open Facts + Verified Crowdsourced Products)
CREATE TABLE products (
    product_id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    barcode             VARCHAR(32) UNIQUE NOT NULL,
    name                TEXT NOT NULL,
    brand               TEXT NOT NULL,
    category            VARCHAR(24) NOT NULL CHECK (category IN ('food', 'cosmetics', 'household')),
    sub_category        VARCHAR(64) NOT NULL,
    ingredients_raw     TEXT NOT NULL,
    ingredients_parsed  JSONB NOT NULL DEFAULT '[]',
    front_of_pack_claims JSONB NOT NULL DEFAULT '[]',
    nutrition_facts     JSONB,
    sustainability_meta JSONB NOT NULL DEFAULT '{}',
    country_of_sale     VARCHAR(8) NOT NULL DEFAULT 'IN',
    price_inr           NUMERIC(10,2),
    price_usd           NUMERIC(10,2),
    availability_regions TEXT[] NOT NULL DEFAULT '{IN}',
    data_source         VARCHAR(32) NOT NULL,
    verification_status VARCHAR(24) NOT NULL DEFAULT 'verified',
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_products_category_sub ON products (category, sub_category);

-- 5. User Accounts & Family Profiles (Encrypted Health Attributes, Pseudonymized)
CREATE TABLE user_accounts (
    user_id                 UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    pseudonym_hash          CHAR(64) UNIQUE NOT NULL,
    consent_health_data     BOOLEAN NOT NULL DEFAULT FALSE,
    consent_version         VARCHAR(24) NOT NULL,
    consent_granted_at      TIMESTAMPTZ,
    on_device_only          BOOLEAN NOT NULL DEFAULT FALSE,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE family_profiles (
    profile_id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id                 UUID NOT NULL REFERENCES user_accounts(user_id) ON DELETE CASCADE,
    display_name            TEXT NOT NULL,
    jurisdiction            VARCHAR(8) NOT NULL DEFAULT 'IN',
    language_code           VARCHAR(10) NOT NULL DEFAULT 'en',
    age_group               VARCHAR(16) NOT NULL DEFAULT 'adult',
    -- Application-layer AES-256-GCM encrypted blob for sensitive health/allergy/pregnancy data
    encrypted_health_blob   BYTEA NOT NULL,
    key_version             SMALLINT NOT NULL DEFAULT 1,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. Scan History & Pantry / Cosmetic Shelf
CREATE TABLE user_shelf_items (
    shelf_item_id       UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id             UUID NOT NULL REFERENCES user_accounts(user_id) ON DELETE CASCADE,
    profile_id          UUID REFERENCES family_profiles(profile_id) ON DELETE SET NULL,
    product_id          UUID NOT NULL REFERENCES products(product_id),
    shelf_type          VARCHAR(24) NOT NULL CHECK (shelf_type IN ('pantry', 'cosmetic_shelf', 'household_closet', 'shopping_list')),
    daily_servings_est  NUMERIC(5,2) NOT NULL DEFAULT 1.0,
    added_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. Crowdsourcing Moderation Queue ("Product Not Found")
CREATE TABLE crowdsource_submissions (
    submission_id       UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    barcode             VARCHAR(32) NOT NULL,
    submitted_payload   JSONB NOT NULL,
    front_photo_uri     TEXT,
    back_photo_uri      TEXT,
    barcode_photo_uri   TEXT,
    ocr_confidence      NUMERIC(4,3),
    moderation_status   VARCHAR(32) NOT NULL DEFAULT 'pending_review',
    reviewer_notes      TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 8. Official Agency Recalls & Regulatory Change Alerts
CREATE TABLE regulatory_notices (
    notice_id           VARCHAR(64) PRIMARY KEY,
    agency              VARCHAR(64) NOT NULL,
    jurisdiction        VARCHAR(16) NOT NULL,
    notice_type         VARCHAR(32) NOT NULL CHECK (notice_type IN ('recall', 'regulatory_change', 'safety_notice')),
    severity            VARCHAR(16) NOT NULL,
    title               TEXT NOT NULL,
    summary             TEXT NOT NULL,
    affected_ingredients TEXT[] NOT NULL DEFAULT '{}',
    source_url          TEXT NOT NULL,
    published_at        DATE NOT NULL
);

-- 9. Immutable Audit Log for KB Edits & Error Reports
CREATE TABLE kb_audit_log (
    audit_id            BIGSERIAL PRIMARY KEY,
    canonical_id        VARCHAR(64),
    action              VARCHAR(32) NOT NULL,
    actor_role          VARCHAR(64) NOT NULL,
    change_summary      JSONB NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
