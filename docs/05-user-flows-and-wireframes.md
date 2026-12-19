# Sample User Flows & Mobile-First UI Wireframes

## 1. End-to-End User Journeys

### Flow A: In-Store Barcode Scan -> Personalized Alert -> Safer Swap
```mermaid
flowchart LR
    A["Open App (In-Store Mode)<br/>Active: Diabetic + Child Profile"] --> B["Point Camera at EAN-13 Barcode"]
    B --> C{"Found in Offline Cache /<br/>Open Facts? (<3s)"}
    C -- Yes --> D["Traffic-Light Score Ring (Red: 12/100)<br/>+ Diabetes Glycemic Alert<br/>+ Greenwashing: 'No Preservatives' Contradicted"]
    D --> E["Tap Any Factor -> View WHO/FSSAI/EFSA Citations"]
    D --> F["Tap 'Safer Alternatives'<br/>(Non-Sponsored, Compatible)"]
    F --> G["PureHarvest Whole Oats (Green: 96/100)<br/>Compatible & ₹60 cheaper -> Add to Shopping List"]
    C -- No --> H["Fallback: Snap Label Photo (OCR)<br/>+ Optional 3-Photo Crowdsource"]
```

### Flow B: Low-Confidence Label Photo OCR -> Manual Repair -> Grounded RAG Q&A
1. User snaps a curved cosmetic bottle label under store glare.
2. CV pipeline applies deskew, glare removal, denoising, and CLAHE contrast enhancement.
3. OCR extracts text, strips marketing blurbs, repairs `S0dium Benz0ate (E2ll)` -> `Sodium Benzoate (E211)` and highlights uncertain tokens with a `78%` confidence badge.
4. User taps the **Manual Correction Screen**, fixes one smudged word, and confirms.
5. Engine detects `Retinol (0.5%)` + `Glycolic Acid (8%)` + `Butylparaben` and displays:
   - **Pregnancy Blocker Alert** (Retinol — EU 2024/996 + dermatology consensus)
   - **Skincare Interaction Warning** (Retinol + Glycolic Acid barrier irritation)
6. User taps **Ask Evidence** and asks *"Is this safe during pregnancy?"* -> RAG Assistant returns cited EU CosIng & clinical dermatology guidance plus medical disclaimer.

### Flow C: Accessibility & Multilingual Regional Flow
1. Low-literacy or visually impaired shopper switches UI to **Hindi (हिन्दी)**, **Tamil (தமிழ்)**, **Kannada (ಕನ್ನಡ)**, or **Bengali (বাংলা)** and enables **High Contrast** mode.
2. Taps **🔊 Listen** -> Web Speech / native TTS speaks a calm, plain-language summary: *"Score 88 out of 100, Grade A. Compatible with your profile. No allergens detected."*

---

## 2. Mobile-First UI Wireframes

### Screen 1: Scan & Verdict Dashboard (390px Mobile Viewport)
```text
+------------------------------------------+
| [KWYB] Know What You Buy   [EN v][🔊][◐] |
| [Scan] [Profile] [Compare] [Shelf] [Ask] |
+------------------------------------------+
| Profile: Expectant Mother (IN)  [Online] |
+------------------------------------------+
|  [  8901058851234  ]   [ 📷 Scan / Go ]  |
|  Or: [ 📸 Upload Label Photo (OCR) ]     |
+------------------------------------------+
|   +--------+   FOOD | NOVA 4 | AVOID     |
|   |  12    |   CrunchBurst Choco Loops   |
|   | /100   |   SnackWave India • ₹245    |
|   +--------+   [RED • GRADE E]           |
|   "Caution — Multiple Risk Factors"      |
+------------------------------------------+
| ⚠️ PERSONALIZED & REGULATORY FLAGS       |
| +--------------------------------------+ |
| | [CRITICAL][PERSONALIZED][STRONG]     | |
| | High Sugar + Refined Maida Load      | |
| | Hazard vs Exposure: Exceeds WHO 25g  | |
| | ideal daily free-sugar limit in 100g | |
| +--------------------------------------+ |
| +--------------------------------------+ |
| | [CRITICAL][EU BANNED][MODERATE]      | |
| | Titanium Dioxide (E171) in Food      | |
| | Banned in EU food since 2022 (EFSA)  | |
| +--------------------------------------+ |
+------------------------------------------+
| 🔎 CLAIMS AUDIT (GREENWASHING: HIGH)     |
| [CONTRADICTED] "No Preservatives"        |
|   -> Contains Sodium Benzoate (E211)     |
| [MISLEADING] "Natural Cocoa Goodness"    |
|   -> Contains Tartrazine (E102), E171    |
+------------------------------------------+
| 📊 SCORE BREAKDOWN (Tap for citations)   |
|  [-18.0] Titanium Dioxide (Rank #11)  v  |
|  [-14.0] High Sugar Load (33.5g/100g) v  |
|  [-14.0] Tartrazine (E102)            v  |
+------------------------------------------+
| ✅ SAFER ALTERNATIVES (Non-Sponsored)    |
|  [96/100 | +84 pts] NutriSimple Oats     |
|  ₹185 (₹60 cheaper) • Compatible  [View] |
+------------------------------------------+
```

### Screen 2: Manual OCR Correction Screen
```text
+------------------------------------------+
| ← Review Scanned Label                   |
+------------------------------------------+
| Confidence: 81.2% [Manual Review Advised]|
| Pipeline: Deskew ✓ Glare ✓ CLAHE ✓       |
+------------------------------------------+
| Auto-Repaired Chemical Names (2):        |
| • S0dium Benz0ate -> Sodium Benzoate     |
| • E2ll            -> E211                |
+------------------------------------------+
| Isolated Ingredients (Tap to edit):      |
| +--------------------------------------+ |
| | Refined Wheat Flour (45%), Sugar,    | |
| | [Sodium Benzoate (E211)],            | |
| | [Maltodextrin], Tartrazine (E102)    | |
| +--------------------------------------+ |
|  [ Retake Photo ]   [ Confirm & Score ]  |
+------------------------------------------+
```
