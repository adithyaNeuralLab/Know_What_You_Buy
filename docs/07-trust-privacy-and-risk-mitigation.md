# Trust, Non-Alarmism, Privacy Compliance & Risk Mitigation

## 1. Scientific Trust & Editorial Charter

1. **Mandatory Medical Disclaimer:** Displayed persistently on every analysis screen and RAG response clarifying the platform is informational and educational—not a substitute for clinical medical, dermatological, or dietary advice.
2. **Source Citations on Every Claim:** Every ingredient summary, regulatory status, and score deduction links to primary authorities (**FDA, EFSA, WHO/JECFA, EU CosIng, EWG Skin Deep, Codex Alimentarius, FSSAI, PubChem, peer-reviewed literature**).
3. **3-Tier Evidence Grading System:**
   - **Strong:** Consensus across multiple major regulatory bodies and/or human clinical/epidemiological trials (e.g., industrial trans fats, major allergens, sodium/blood pressure).
   - **Moderate:** Restricted/precautionary action by at least one major agency or consistent animal/mechanistic evidence with exposure uncertainty (e.g., IARC Group 2B aspartame, EU E171 food ban, butylparaben).
   - **Limited:** Emerging or preliminary in-vitro/observational studies only; clearly labeled as uncertain so users are never misled.
4. **Hazard vs. Risk at Typical Exposure (Anti-Alarmism):**
   - Explicitly separates **intrinsic hazard** (e.g., IARC 2B classification) from **real-world risk at normal dose** (e.g., JECFA ADI = 40 mg/kg/day).
   - Actively debunks viral health myths calmly (e.g., clarifying that SLS is a barrier irritant, *not* a carcinogen; MSG is safe at normal culinary doses).
5. **Independence, Bias & Conflict-of-Interest Policy:**
   - **Zero Sponsored Scores or Paid Alternative Placements.** Brands cannot pay to raise scores, hide flags, or appear in safer alternatives.
   - B2B API revenue (retailers/NGOs/researchers) is contractually firewalled from the editorial Knowledge Base.
6. **Expert Advisory Board & Audit Cadence:**
   - Quarterly full-KB audits by independent toxicologists, registered dietitians, pediatricians, and dermatologists.
   - Public versioned changelog (`kb_version`) + one-tap **Report an Error** channel (`POST /api/v1/feedback/error`) with SLA tracking.

---

## 2. Privacy & Regulatory Compliance (GDPR & India DPDP Act 2023)

Health conditions (diabetes, pregnancy, allergies) constitute **Sensitive Personal Data / Special Category Data** under GDPR Art. 9 and protected personal data under India's **Digital Personal Data Protection (DPDP) Act 2023**.

| Principle | Concrete Engineering Implementation |
|---|---|
| **Explicit, Granular Consent** | Opt-in consent captured before storing any health/allergy/pregnancy attributes (`POST /api/v1/privacy/consent`); app remains fully usable for anonymous barcode scanning without creating an account. |
| **On-Device Processing Option** | Users can toggle `on_device_only: true` so health profiles never leave the device; personalization runs locally against cached KB rules. |
| **Data Minimization & Pseudonymization** | Profiles store only clinical flags (e.g., `diabetes`, `peanut`), never legal names, government IDs, or medical records; identity tables are pseudonymized via SHA-256 hashes. |
| **Encryption** | TLS 1.3 in transit; application-layer **AES-256-GCM** envelope encryption at rest (`encrypted_health_blob` in PostgreSQL) with rotated KMS keys. |
| **Right to Erasure & Portability** | One-tap account & health profile deletion (`DELETE /api/v1/privacy/erase/{user_id}`) fulfilling GDPR Art. 17 & India DPDP Act Sec. 12, plus JSON data export. |
| **No Ad-Tech Sharing** | Zero third-party ad SDKs or behavioral data brokers; scan histories are never sold to insurers or marketers. |

---

## 3. Risk Mitigation: Misinformation, Allergen Liability & OCR Errors

| Risk Area | Failure Mode | Mitigation Control |
|---|---|---|
| **Severe Allergy False Negative** | OCR misses smudged "Contains Peanut" or brand silently reformulates product. | Prominent persistent banner: *"Always verify the physical package for the latest allergen & cross-contamination statement."* Force manual confirmation whenever OCR confidence < 85%; trigger re-verification alerts when crowdsourced photos show label changes. |
| **LLM / RAG Hallucination** | Conversational assistant fabricates a pregnancy clearance or invents a study. | Strict retrieval-only RAG guardrail: refuses to answer if KB retrieval is empty; validates every entity against `KB_BY_ID`; deterministic fallback mode with verbatim citations. |
| **Brand Defamation / Legal Liability** | Manufacturer disputes a red flag or greenwashing verdict. | Every flag is strictly anchored to verbatim regulatory texts (FSSAI, FDA, EFSA, EU CosIng) and objective label text comparisons; manufacturers have a formal documented evidence-submission channel to update reformulated products. |
| **Malicious Crowdsourcing** | Competitor uploads fake hazardous ingredients to sabotage a rival product. | Multi-stage moderation: automated barcode-to-photo OCR consistency check + dual-source verification before a crowdsourced submission goes live. |
