# REST API v1 Specification

Interactive OpenAPI documentation is automatically served at `/docs` when running the FastAPI application ([backend/app/main.py](file:///run/media/adithya-m/New%20Volume/GITHUB/Git_Updates/Know_What_You_Buy/backend/app/main.py)). The machine-readable contract is also available in [docs/openapi.yaml](file:///run/media/adithya-m/New%20Volume/GITHUB/Git_Updates/Know_What_You_Buy/docs/openapi.yaml).

## Endpoint Summary

| Method | Path | Phase | Purpose | Target SLA |
|---|---|---|---|---|
| `GET` | `/health` | Phase 1 | Service health & KB audit version metadata | < 50ms |
| `GET` | `/api/v1/products` | Phase 1 | List/filter verified catalog products by category | < 150ms |
| `POST` | `/api/v1/scan/barcode` | Phase 1 | Validate EAN/UPC checksum, lookup product, return full transparency analysis | < 3,000ms |
| `POST` | `/api/v1/scan/ocr` | Phase 1 | Run OCR preprocessing/isolation/fuzzy repair + full ingredient analysis | < 8,000ms |
| `GET` | `/api/v1/kb/ingredients` | Phase 1 | Search curated Knowledge Base by name, E-number, INCI, or synonym | < 100ms |
| `POST` | `/api/v1/compare` | Phase 2 | Side-by-side comparison of 2+ products with profile-aware recommendation | < 400ms |
| `POST` | `/api/v1/crowdsource/product` | Phase 2 | Submit missing product (front, back, barcode photos + draft text) to moderation | < 500ms |
| `POST` | `/api/v1/feedback/error` | Phase 2 | Report incorrect ingredient/score/claim data for expert audit | < 300ms |
| `GET` | `/api/v1/recalls` | Phase 2 | Official agency recalls & regulatory change alerts (FSSAI, FDA, EU, CPSC) | < 150ms |
| `POST` | `/api/v1/privacy/consent` | Phase 2 | Record explicit GDPR / India DPDP Act health-processing consent | < 150ms |
| `DELETE` | `/api/v1/privacy/erase/{user_id}` | Phase 2 | Execute Right to Erasure (GDPR Art. 17 / DPDP Sec. 12) | < 500ms |
| `POST` | `/api/v1/shelf/exposure` | Phase 3 | Cumulative daily sugar/sodium/caffeine/additive & cross-product interaction check | < 350ms |
| `POST` | `/api/v1/assistant/ask` | Phase 3 | Strictly KB-grounded RAG Q&A with citations & medical disclaimer | < 2,500ms |
| `POST` | `/api/v1/b2b/score` | Phase 3 | B2B API for retailers, NGOs, and researchers to evaluate formulations | < 500ms |

## Sample Request & Response (`POST /api/v1/scan/barcode`)

```json
{
  "barcode": "8901058851234",
  "profile": {
    "display_name": "Diabetes + Child Household",
    "jurisdiction": "IN",
    "medical_conditions": ["diabetes"],
    "children_in_household": true
  }
}
```

**Response Highlights:**
- `lookup`: `{ checksum_valid, format: "EAN-13", cache_hit: true, latency_ms, sla_target_ms: 3000 }`
- `analysis.score`: `{ score: 12, traffic_light: "red", letter_grade: "E", nova_group: 4, formula_name, factors: [...] }`
- `analysis.personalization`: `{ compatible, compatibility_status, blockers, cautions, personalized_alerts }`
- `analysis.claims_verification`: `{ greenwashing_risk: "high", claim_verdicts: [{ claim: "No Preservatives", verdict: "contradicted", evidence_ingredients: ["Sodium Benzoate"] }] }`
- `analysis.alternatives`: `{ editorial_policy: "100% Non-Sponsored...", alternatives: [...] }`
- `analysis.trust_metadata`: `{ kb_version, kb_last_audited, sponsored_content: false, medical_disclaimer }`
