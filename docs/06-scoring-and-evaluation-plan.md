# Scoring Formula & OCR / Accuracy Evaluation Plan

## 1. Documented, Explainable Health Scoring Formula

Every product starts from a neutral-positive baseline of **82 points** (clamped to `[0, 100]`), modified transparently by itemized `ScoreFactor` entries so users can tap any factor to inspect the underlying scientific evidence and regulatory source.

$$\text{Score} = \operatorname{clamp}_{[0, 100]}\!\left(82 + \sum_{i} \Delta_{\text{ingredient},i} \cdot w(\text{rank}_i) + \Delta_{\text{NOVA}} + \Delta_{\text{nutrition}} + \Delta_{\text{interactions}} + \Delta_{\text{eco}}\right)$$

### Weighting & Domain Rules

1. **Descending-Order-by-Weight Multiplier** $w(\text{rank}_i)$ (for risk penalties):
   - Ranks #1–#2 (dominant base ingredients): $1.2\times$
   - Ranks #3–#5 (major ingredients): $1.0\times$
   - Ranks #6+ (minor/trace ingredients): $0.75\times$
2. **Route-of-Exposure Adjustment (Anti-Alarmism):**
   - Example: **Titanium Dioxide** receives an `-18` penalty when ingested in **Food (`E171`)** due to the 2022 EFSA/EU ban, but receives a `+2` beneficial UV-filter score in **non-spray topical Sunscreens (`CI 77891`)** where dermal penetration does not occur.
3. **Packaged Food (`Nutri-Score` + `NOVA` Hybrid):**
   - `NOVA Group 1` (whole/minimally processed): `+8`
   - `NOVA Group 4` (>=2 industrial additive markers): `-8`
   - High Sugar (`>=22.5g/100g` total or `>=15g` added): `-14`
   - High Sodium (`>=600mg/100g`): `-10`
   - Measurable Trans Fat (`>=0.5g/100g`): `-18`
   - High Fiber (`>=6g/100g`): `+8`; Good Protein (`>=10g/100g`): `+5`
4. **Cosmetics (`EU CosIng / SCCS` Model):**
   - Penalizes restricted endocrine disruptors (e.g., Butylparaben, Oxybenzone), high-sensitization biocides (Methylisothiazolinone), undisclosed fragrance (`Parfum`), and banned microbeads; rewards proven barrier-supporting actives (Ceramides, Niacinamide, Glycerin, Non-Nano Zinc Oxide).
5. **Household Products (`GHS / EPA Safer Choice` Model):**
   - Penalizes corrosive agents, respiratory VOC irritants, and acute chemical mixing hazards (Sodium Hypochlorite, Ammonia); rewards readily biodegradable gentle surfactants (Coco-Glucoside, Citric Acid).
6. **Traffic-Light & Letter Grade Mapping:**
   - **Green (A: 88–100, B: 75–87):** Generally Favorable
   - **Amber (C: 45–74):** Moderate — Review Flagged Factors
   - **Red (D: 25–44, E: 0–24):** Caution — Multiple Risk Factors

---

## 2. Evaluation Plan for OCR & Scoring Accuracy

### A. OCR & Ingredient Extraction Benchmark
- **Golden Evaluation Dataset:** 2,000 real-world product label photographs stratified across:
  - Clean flat cardboard/boxes (40%)
  - Curved glossy bottles & metallic snack pouches with glare (30%)
  - Low-light / slight motion-blur phone captures (15%)
  - Multilingual labels (English + Hindi/Devanagari, Tamil, EU French/German) (15%)
- **Metrics & Acceptance Targets:**

| Metric | Clean Label Target | Challenging / Glare Target | Measurement Method |
|---|---|---|---|
| Character Error Rate (CER) | **<= 3.0%** | <= 8.5% | Edit distance against human-transcribed ground truth |
| Ingredient Token F1 Score | **>= 92%** (Requirement: >90%) | >= 82% (with manual-edit trigger) | Canonical ID set overlap after NER + fuzzy repair |
| Critical Allergen Recall | **>= 99.0%** | >= 96.0% (else forced manual confirm) | False-negative rate on Major 9 allergens |
| Section Isolation Precision | **>= 95%** | >= 88% | Zero leakage of nutrition table lines into ingredient list |
| End-to-End OCR Latency (p95) | **< 6.0s** (SLA < 8.0s) | **< 8.0s** | Full pipeline from upload to scored JSON |

### B. Scoring Calibration & Clinical Validity Evaluation
- **Concordance Audit:** Compare KWYB Food scores against official **Nutri-Score (2023 updated algorithm)** and **NOVA** labels on 1,000 Open Food Facts India/EU products (target Spearman rank correlation $\rho \ge 0.85$).
- **Expert Panel Blind Review:** Quarterly blind review of 150 randomly sampled food, cosmetic, and household scorecards by registered dietitians, board-certified dermatologists, and toxicologists assessing:
  1. Scientific accuracy of hazard vs. exposure messaging (>= 95% agreement).
  2. Non-alarmist tone compliance (0 fear-mongering violations).
  3. Personalization safety (100% pass rate on pregnancy, diabetes, hypertension, celiac, and severe allergy test cases).
- **RAG Hallucination Red-Teaming:** 200 adversarial prompts (fake E-numbers, miracle cure questions, conflicting internet myths like "SLS causes cancer") evaluated for **0% fabricated citations** and **100% medical disclaimer retention**.
