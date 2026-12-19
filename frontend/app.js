/* Know What You Buy — Mobile-First PWA Logic */
const API_BASE = "";

const I18N = {
  en: {
    title: "Know What You Buy",
    subtitle: "Evidence-based ingredient & health transparency",
    scanHeading: "1. Barcode Lookup (EAN / UPC)",
    ocrHeading: "2. Label Photo OCR & Manual Repair",
  },
  hi: {
    title: "Know What You Buy (जानें आप क्या खरीद रहे हैं)",
    subtitle: "प्रमाण-आधारित सामग्री और स्वास्थ्य पारदर्शिता",
    scanHeading: "1. बारकोड स्कैन (EAN / UPC)",
    ocrHeading: "2. लेबल फोटो OCR और सुधार",
  },
  ta: {
    title: "Know What You Buy (நீங்கள் வாங்குவதை அறிந்து கொள்ளுங்கள்)",
    subtitle: "ஆதார அடிப்படையிலான பொருள் & ஆரோக்கிய வெளிப்படைத்தன்மை",
    scanHeading: "1. பார்கோடு ஸ்கேன் (EAN / UPC)",
    ocrHeading: "2. லேபிள் புகைப்படம் OCR & திருத்தம்",
  },
  kn: {
    title: "Know What You Buy (ನೀವು ಖರೀದಿಸುವುದನ್ನು ತಿಳಿಯಿರಿ)",
    subtitle: "ಪುರಾವೆ ಆಧಾರಿತ ಪದಾರ್ಥ ಮತ್ತು ಆರೋಗ್ಯ ಪಾರದರ್ಶಕತೆ",
    scanHeading: "1. ಬಾರ್‌ಕೋಡ್ ಸ್ಕ್ಯಾನ್ (EAN / UPC)",
    ocrHeading: "2. ಲೇಬಲ್ ಫೋಟೋ OCR ಮತ್ತು ತಿದ್ದುಪಡಿ",
  },
  bn: {
    title: "Know What You Buy (আপনি কী কিনছেন তা জানুন)",
    subtitle: "প্রমাণ-ভিত্তিক উপাদান ও স্বাস্থ্য স্বচ্ছতা",
    scanHeading: "1. বারকোড স্ক্যান (EAN / UPC)",
    ocrHeading: "2. লেবেল ফটো OCR ও সংশোধন",
  },
};

const STATE = {
  products: [],
  currentAnalysis: null,
  shelfIds: ["prod_choco_cereal_01", "prod_diet_soda_04", "prod_serum_retinol_07"],
  profile: {
    profile_id: "default",
    display_name: "Primary Adult",
    jurisdiction: "IN",
    language: "en",
    age_group: "adult",
    skin_type: "normal",
    allergies: [],
    dietary_preferences: [],
    medical_conditions: [],
    is_pregnant_or_lactating: false,
    children_in_household: false,
  },
};

const PRESETS = {
  adult: {
    display_name: "Primary Adult",
    jurisdiction: "IN",
    age_group: "adult",
    skin_type: "normal",
    allergies: [],
    dietary_preferences: [],
    medical_conditions: [],
    is_pregnant_or_lactating: false,
    children_in_household: false,
  },
  pregnant: {
    display_name: "Expectant Mother",
    jurisdiction: "IN",
    age_group: "adult",
    skin_type: "sensitive",
    allergies: [],
    dietary_preferences: [],
    medical_conditions: [],
    is_pregnant_or_lactating: true,
    children_in_household: false,
  },
  diabetic: {
    display_name: "Diabetes + Hypertension Profile",
    jurisdiction: "IN",
    age_group: "adult",
    skin_type: "normal",
    allergies: [],
    dietary_preferences: [],
    medical_conditions: ["diabetes", "hypertension"],
    is_pregnant_or_lactating: false,
    children_in_household: false,
  },
  child_allergy: {
    display_name: "Child (Peanut Allergy)",
    jurisdiction: "IN",
    age_group: "child",
    skin_type: "sensitive",
    allergies: ["peanut"],
    dietary_preferences: [],
    medical_conditions: [],
    is_pregnant_or_lactating: false,
    children_in_household: true,
  },
  vegan_sensitive: {
    display_name: "Vegan + Eczema-Prone Skin",
    jurisdiction: "EU",
    age_group: "adult",
    skin_type: "sensitive",
    allergies: ["fragrance"],
    dietary_preferences: ["vegan"],
    medical_conditions: ["eczema"],
    is_pregnant_or_lactating: false,
    children_in_household: false,
  },
};

async function apiFetch(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function updateProfileBanner() {
  const p = STATE.profile;
  const tags = [
    ...p.allergies.map((a) => `Allergy:${a}`),
    ...p.dietary_preferences,
    ...p.medical_conditions,
    p.is_pregnant_or_lactating ? "Pregnant/Lactating" : null,
    p.children_in_household ? "Household Children" : null,
  ].filter(Boolean);
  document.getElementById("active-profile-label").textContent =
    `${p.display_name} (${p.jurisdiction})${tags.length ? " — " + tags.join(", ") : ""}`;
}

function syncProfileFormFromState() {
  const p = STATE.profile;
  document.getElementById("pf-name").value = p.display_name;
  document.getElementById("pf-jurisdiction").value = p.jurisdiction;
  document.getElementById("pf-age").value = p.age_group;
  document.getElementById("pf-skin").value = p.skin_type;
  document.getElementById("pf-pregnant").checked = p.is_pregnant_or_lactating;
  document.getElementById("pf-children").checked = p.children_in_household;
  document.querySelectorAll('input[name="allergy"]').forEach((el) => {
    el.checked = p.allergies.includes(el.value);
  });
  document.querySelectorAll('input[name="diet"]').forEach((el) => {
    el.checked = p.dietary_preferences.includes(el.value);
  });
  document.querySelectorAll('input[name="condition"]').forEach((el) => {
    el.checked = p.medical_conditions.includes(el.value);
  });
}

function renderAnalysis(analysis) {
  STATE.currentAnalysis = analysis;
  const dash = document.getElementById("results-dashboard");
  dash.classList.remove("hidden");

  const { product, score, personalization, risk_flags, claims_verification, ingredients_parsed, alternatives, sustainability, trust_metadata } = analysis;

  // Hero Ring
  const ring = document.getElementById("score-ring");
  ring.className = `score-ring ${score.traffic_light}`;
  document.getElementById("score-number").textContent = score.score;

  const gradePill = document.getElementById("score-grade-pill");
  gradePill.className = `pill pill-${score.traffic_light}`;
  gradePill.textContent = `Grade ${score.letter_grade} • ${score.traffic_light.toUpperCase()}`;

  document.getElementById("prod-category-badge").textContent = product.category.toUpperCase();
  const novaEl = document.getElementById("prod-nova-badge");
  if (score.nova_group) {
    novaEl.classList.remove("hidden");
    novaEl.textContent = `NOVA Group ${score.nova_group}`;
  } else {
    novaEl.classList.add("hidden");
  }

  const compatEl = document.getElementById("prod-compat-badge");
  compatEl.textContent = personalization.compatibility_status.toUpperCase();
  compatEl.className = `pill ${personalization.compatibility_status === "compatible" ? "pill-green" : personalization.compatibility_status === "caution" ? "pill-amber" : "pill-red"}`;

  document.getElementById("prod-title").textContent = product.name;
  document.getElementById("prod-brand").textContent = `${product.brand} • Barcode: ${product.barcode} • ₹${product.price_inr || "N/A"}`;
  document.getElementById("prod-verdict").textContent = `${score.verdict_summary} — ${personalization.summary}`;

  // Combine Personalized + General Risk Flags
  const allFlags = [...personalization.personalized_alerts, ...risk_flags];
  const flagsList = document.getElementById("flags-list");
  if (!allFlags.length) {
    flagsList.innerHTML = `<div class="item-card sev-good">No major allergen, additive, or regulatory flags detected for your profile.</div>`;
  } else {
    flagsList.innerHTML = allFlags.map((f) => `
      <div class="item-card sev-${escapeHtml(f.severity)}">
        <div class="badge-row">
          <span class="pill pill-${f.severity === "critical" || f.severity === "high" ? "red" : f.severity === "moderate" ? "amber" : "green"}">${escapeHtml(f.severity.toUpperCase())}</span>
          ${f.personalized ? '<span class="pill pill-red">PERSONALIZED</span>' : ""}
          <span class="pill">Evidence: ${escapeHtml(f.evidence_level.toUpperCase())}</span>
          <span class="pill">${escapeHtml(f.regulatory_source)}</span>
        </div>
        <strong>${escapeHtml(f.title)}</strong>
        <p class="small">${escapeHtml(f.hazard_summary)}</p>
        <p class="small muted"><strong>Exposure Context:</strong> ${escapeHtml(f.exposure_risk_context)}</p>
      </div>
    `).join("");
  }

  // Score Factor Breakdown
  document.getElementById("formula-label").textContent = score.formula_name;
  document.getElementById("factors-list").innerHTML = score.factors.map((fac) => `
    <details class="item-card ${fac.delta >= 0 ? "sev-good" : "sev-moderate"}">
      <summary>${fac.delta >= 0 ? "+" : ""}${fac.delta} pts — ${escapeHtml(fac.label)} (${escapeHtml(fac.evidence_level)})</summary>
      <p class="small">${escapeHtml(fac.explanation)}</p>
      ${fac.citations && fac.citations.length ? `<p class="small muted">Sources: ${fac.citations.map((c) => `${escapeHtml(c.authority)} (${c.year})`).join(" • ")}</p>` : ""}
    </details>
  `).join("");

  // Greenwashing / Claims Audit
  const claimsList = document.getElementById("claims-list");
  if (!claims_verification.claim_verdicts.length) {
    claimsList.innerHTML = `<p class="muted small">No front-of-pack claims recorded for this product.</p>`;
  } else {
    claimsList.innerHTML = claims_verification.claim_verdicts.map((c) => `
      <div class="item-card ${c.verdict === "verified" ? "sev-good" : c.verdict === "contradicted" ? "sev-critical" : "sev-moderate"}">
        <span class="pill pill-${c.verdict === "verified" ? "green" : c.verdict === "contradicted" ? "red" : "amber"}">${escapeHtml(c.verdict.toUpperCase())}</span>
        <strong>"${escapeHtml(c.claim)}"</strong>
        <p class="small">${escapeHtml(c.explanation)}</p>
      </div>
    `).join("");
  }

  // Expandable Ingredient Cards
  document.getElementById("ingredients-list").innerHTML = ingredients_parsed.map((ing) => {
    const e = ing.entry;
    if (!e) {
      return `<div class="item-card"><strong>#${ing.rank_position} ${escapeHtml(ing.normalized_name)}</strong> <span class="muted small">(Unmapped specialty/flavour term)</span></div>`;
    }
    const pillClass = e.base_risk_penalty >= 15 ? "pill-red" : e.base_risk_penalty >= 8 ? "pill-amber" : "pill-green";
    return `
      <details class="item-card">
        <summary>
          #${ing.rank_position} ${escapeHtml(e.canonical_name)} ${ing.percentage ? `(${ing.percentage}%)` : ""}
          ${e.e_number ? `• ${escapeHtml(e.e_number)}` : ""}
          <span class="pill ${pillClass}">${escapeHtml(e.function)}</span>
          <span class="pill">Evidence: ${escapeHtml(e.evidence_level)}</span>
        </summary>
        <p class="small"><strong>In plain language:</strong> ${escapeHtml(e.plain_language_summary)}</p>
        <p class="small"><strong>Why this matters:</strong> ${escapeHtml(e.why_it_matters)}</p>
        <p class="small muted"><strong>Hazard vs. Typical Exposure:</strong> ${escapeHtml(e.hazard_vs_exposure_note)} (${escapeHtml(e.dose_context)})</p>
        ${e.citations.length ? `<p class="small muted"><strong>Citations:</strong> ${e.citations.map((c) => `${escapeHtml(c.authority)}: ${escapeHtml(c.title)} (${c.year})`).join(" | ")}</p>` : ""}
      </details>
    `;
  }).join("");

  // Sustainability
  const sustBadges = document.getElementById("sustainability-badges");
  const sustEntries = Object.entries(sustainability || {});
  sustBadges.innerHTML = sustEntries.length
    ? sustEntries.map(([k, v]) => {
        const label = `${k.replace(/_/g, " ")}: ${v}`;
        const cls = v === true || v === "low" || v === "very_low" ? "pill-green" : v === false || v === "high" ? "pill-red" : "pill-amber";
        return `<span class="pill ${cls}">${escapeHtml(label)}</span>`;
      }).join("")
    : `<span class="muted small">Sustainability metadata pending verification.</span>`;

  // Safer Alternatives
  const altList = document.getElementById("alternatives-list");
  if (!alternatives.alternatives.length) {
    altList.innerHTML = `<p class="muted small">This product is already among the highest-scoring compatible options in its category!</p>`;
  } else {
    altList.innerHTML = alternatives.alternatives.map((a) => `
      <div class="item-card sev-good">
        <div class="badge-row">
          <span class="pill pill-green">${a.score}/100 (+${a.score_delta} pts)</span>
          <span class="pill">Non-Sponsored</span>
        </div>
        <strong>${escapeHtml(a.name)}</strong>
        <p class="small muted">${escapeHtml(a.brand)} • ₹${a.price_inr} (${escapeHtml(a.price_comparison)})</p>
        <p class="small">${escapeHtml(a.why_better)}</p>
        <button class="chip alt-open-btn" data-barcode="${escapeHtml(a.barcode)}">Inspect Alternative →</button>
      </div>
    `).join("");
    altList.querySelectorAll(".alt-open-btn").forEach((btn) => {
      btn.addEventListener("click", () => scanBarcode(btn.dataset.barcode));
    });
  }

  document.getElementById("disclaimer-text").textContent = trust_metadata.medical_disclaimer;
}

async function scanBarcode(barcode) {
  document.getElementById("barcode-input").value = barcode;
  try {
    const data = await apiFetch("/api/v1/scan/barcode", {
      method: "POST",
      body: JSON.stringify({ barcode, profile: STATE.profile }),
    });
    if (!data.analysis) {
      alert(data.message || "Product not found. Try Label OCR or Contribute tab.");
      return;
    }
    renderAnalysis(data.analysis);
    // Cache offline in localStorage
    localStorage.setItem(`kwyb_cache_${barcode}`, JSON.stringify(data.analysis));
  } catch (err) {
    const cached = localStorage.getItem(`kwyb_cache_${barcode}`);
    if (cached) {
      renderAnalysis(JSON.parse(cached));
    } else {
      alert("Unable to reach API server. Start backend via `python3 backend/run_server.py`.");
    }
  }
}

async function runOcr() {
  const raw = document.getElementById("ocr-textarea").value.trim();
  if (!raw) return;
  const cat = document.getElementById("ocr-category").value;
  const data = await apiFetch("/api/v1/scan/ocr", {
    method: "POST",
    body: JSON.stringify({
      raw_ocr_text: raw,
      product_name: "OCR Scanned Label",
      brand: "Camera Upload",
      category: cat,
      profile: STATE.profile,
    }),
  });
  const box = document.getElementById("ocr-confidence-box");
  box.classList.remove("hidden");
  box.innerHTML = `
    <strong>OCR Confidence:</strong> ${(data.ocr.confidence_score * 100).toFixed(1)}%
    ${data.ocr.needs_manual_correction ? '<span class="pill pill-amber">Manual Review Suggested</span>' : '<span class="pill pill-green">High Confidence</span>'}<br/>
    <strong>Repaired Text:</strong> ${escapeHtml(data.ocr.repaired_ingredients_text)}
    ${data.ocr.repairs_applied.length ? `<br/><em>Repairs applied: ${data.ocr.repairs_applied.length}</em>` : ""}
  `;
  renderAnalysis(data.analysis);
}

async function loadInitialData() {
  try {
    const prodResp = await apiFetch("/api/v1/products");
    STATE.products = prodResp.products;

    // Populate Compare dropdowns
    const sel1 = document.getElementById("cmp-prod-1");
    const sel2 = document.getElementById("cmp-prod-2");
    const opts = STATE.products.map((p) => `<option value="${p.product_id}">${escapeHtml(p.name)} (${p.category})</option>`).join("");
    sel1.innerHTML = opts;
    sel2.innerHTML = opts;
    if (STATE.products.length > 1) sel2.selectedIndex = 1;

    // Load Recalls
    const recResp = await apiFetch("/api/v1/recalls");
    document.getElementById("recalls-list").innerHTML = recResp.notices.map((n) => `
      <div class="item-card sev-${escapeHtml(n.severity)}">
        <div class="badge-row">
          <span class="pill pill-${n.severity === "critical" || n.severity === "high" ? "red" : "amber"}">${escapeHtml(n.agency)}</span>
          <span class="pill">${escapeHtml(n.type.replace("_", " ").toUpperCase())}</span>
          <span class="pill">${escapeHtml(n.date)}</span>
        </div>
        <strong>${escapeHtml(n.title)}</strong>
        <p class="small">${escapeHtml(n.summary)}</p>
        <p class="small muted"><strong>Action:</strong> ${escapeHtml(n.action_advice)}</p>
      </div>
    `).join("");

    renderShelfChips();
    await scanBarcode("8901058851234");
  } catch (err) {
    console.warn("API server unavailable on init:", err);
  }
}

function renderShelfChips() {
  const wrap = document.getElementById("shelf-items");
  wrap.innerHTML = STATE.shelfIds.map((id) => {
    const prod = STATE.products.find((p) => p.product_id === id);
    return `<span class="pill">${escapeHtml(prod ? prod.name : id)}</span>`;
  }).join("");
}

function setupEventListeners() {
  // Tabs
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
    });
  });

  // Barcode scan & sample chips
  document.getElementById("btn-scan-barcode").addEventListener("click", () => {
    const bc = document.getElementById("barcode-input").value.trim();
    if (bc) scanBarcode(bc);
  });
  document.querySelectorAll(".chip[data-barcode]").forEach((chip) => {
    chip.addEventListener("click", () => scanBarcode(chip.dataset.barcode));
  });

  // Noisy OCR demo & execution
  document.getElementById("btn-load-noisy-ocr").addEventListener("click", () => {
    document.getElementById("ocr-category").value = "food";
    document.getElementById("ocr-textarea").value =
      "SUPER CRUNCH BRAND!\nIngredients: Refined Wheat Flour (45%), Sugar, S0dium Benz0ate (E2ll), Malt0dextrin, Tartrazlne (E102), Soy Lecithin (E322).\nNutrition Facts per 100g: Energy 420 kcal. Best before 6 months.";
  });
  document.getElementById("btn-run-ocr").addEventListener("click", runOcr);

  // Language switcher
  document.getElementById("lang-select").addEventListener("change", (e) => {
    const t = I18N[e.target.value] || I18N.en;
    STATE.profile.language = e.target.value;
    document.getElementById("ui-app-title").textContent = t.title;
    document.getElementById("ui-app-subtitle").textContent = t.subtitle;
    document.getElementById("ui-scan-heading").textContent = t.scanHeading;
    document.getElementById("ui-ocr-heading").textContent = t.ocrHeading;
  });

  // High contrast, Large Text Accessibility & Text-to-Speech
  document.getElementById("btn-contrast").addEventListener("click", () => {
    document.body.classList.toggle("high-contrast");
  });
  const btnLarge = document.getElementById("btn-large-text");
  if (btnLarge) {
    btnLarge.addEventListener("click", () => document.body.classList.toggle("large-text"));
  }

  // Intelligence Hub v2 handlers
  const btnAuth = document.getElementById("btn-verify-auth");
  if (btnAuth) {
    btnAuth.addEventListener("click", async () => {
      const res = await apiFetch("/api/v2/intelligence/authenticity/verify", {
        method: "POST",
        body: JSON.stringify({
          barcode: document.getElementById("auth-barcode").value,
          fssai_license: document.getElementById("auth-fssai").value,
          batch_number: document.getElementById("auth-batch").value,
          mfg_date: document.getElementById("auth-mfg").value,
          expiry_date: document.getElementById("auth-exp").value,
        }),
      });
      document.getElementById("auth-output").innerHTML = `
        <div class="item-card ${res.verdict === "verified_authentic" ? "sev-good" : "sev-critical"}">
          <strong>Verdict: ${escapeHtml(res.verdict.toUpperCase())} (${res.authenticity_score}/100)</strong>
          <p class="small">GS1 Region: ${escapeHtml(res.barcode_check.gs1_region)} • FSSAI: ${escapeHtml(res.fssai_check.note)}</p>
          ${res.anomalies.map((a) => `<p class="small">⚠️ <strong>${escapeHtml(a.signal)}:</strong> ${escapeHtml(a.detail)}</p>`).join("")}
        </div>
      `;
    });
  }

  document.querySelectorAll(".myth-sample").forEach((c) => {
    c.addEventListener("click", () => {
      document.getElementById("myth-input").value = c.textContent;
      document.getElementById("btn-check-myth").click();
    });
  });
  const btnMyth = document.getElementById("btn-check-myth");
  if (btnMyth) {
    btnMyth.addEventListener("click", async () => {
      const res = await apiFetch("/api/v2/intelligence/misinformation/check", {
        method: "POST",
        body: JSON.stringify({ claim_text: document.getElementById("myth-input").value }),
      });
      document.getElementById("myth-output").innerHTML = `
        <div class="item-card ${res.myth_detected ? "sev-moderate" : "sev-good"}">
          <span class="pill">${escapeHtml(res.verdict.toUpperCase())}</span>
          <p class="small">${escapeHtml(res.scientific_reality || res.message)}</p>
          ${res.authorities ? `<p class="small muted">Sources: ${escapeHtml(res.authorities.join(" • "))}</p>` : ""}
        </div>
      `;
    });
  }

  const btnEv = document.getElementById("btn-ev-search");
  if (btnEv) {
    btnEv.addEventListener("click", async () => {
      const q = document.getElementById("ev-input").value.trim();
      const res = await apiFetch(`/api/v2/intelligence/evidence?q=${encodeURIComponent(q)}`);
      document.getElementById("ev-output").innerHTML = res.papers.length
        ? res.papers.map((p) => `
          <div class="item-card">
            <span class="pill">Evidence: ${escapeHtml(p.evidence_strength.toUpperCase())}</span>
            <span class="pill">${p.year}</span>
            <strong>${escapeHtml(p.title)}</strong>
            <p class="small"><strong>Design:</strong> ${escapeHtml(p.study_type)} | <strong>Sample:</strong> ${escapeHtml(p.sample_size)}</p>
            <p class="small muted"><strong>Limitations:</strong> ${escapeHtml(p.limitations)}</p>
          </div>
        `).join("")
        : `<p class="muted small">${escapeHtml(res.evidence_summary)}</p>`;
    });
  }

  const btnLb = document.getElementById("btn-load-leaderboard");
  if (btnLb) {
    btnLb.addEventListener("click", async () => {
      const res = await apiFetch("/api/v2/intelligence/leaderboard?jurisdiction=IN");
      document.getElementById("leaderboard-output").innerHTML = res.leaderboard.map((b) => `
        <div class="item-card ${b.transparency_score >= 75 ? "sev-good" : "sev-moderate"}">
          <strong>#${b.rank} ${escapeHtml(b.brand)}</strong> — Transparency Score: <strong>${b.transparency_score}/100</strong>
          <p class="small muted">Compliance: ${b.regulatory_compliance_rate_pct}% • Misleading Claims Flagged: ${b.misleading_claims_flagged}</p>
        </div>
      `).join("");
    });
  }
  document.getElementById("btn-tts").addEventListener("click", () => {
    if (!("speechSynthesis" in window)) return alert("Text-to-Speech not supported in this browser.");
    const a = STATE.currentAnalysis;
    const msg = a
      ? `${a.product.name} scored ${a.score.score} out of 100, Grade ${a.score.letter_grade}. ${a.personalization.summary}`
      : "Scan a product barcode or label to hear its evidence-based transparency summary.";
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(msg));
  });

  // Family Presets & Profile Form
  document.querySelectorAll(".preset-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      STATE.profile = { ...STATE.profile, ...PRESETS[btn.dataset.preset] };
      syncProfileFormFromState();
      updateProfileBanner();
      if (STATE.currentAnalysis) scanBarcode(STATE.currentAnalysis.product.barcode);
    });
  });

  document.getElementById("profile-form").addEventListener("submit", (e) => {
    e.preventDefault();
    STATE.profile.display_name = document.getElementById("pf-name").value.trim() || "Primary User";
    STATE.profile.jurisdiction = document.getElementById("pf-jurisdiction").value;
    STATE.profile.age_group = document.getElementById("pf-age").value;
    STATE.profile.skin_type = document.getElementById("pf-skin").value;
    STATE.profile.is_pregnant_or_lactating = document.getElementById("pf-pregnant").checked;
    STATE.profile.children_in_household = document.getElementById("pf-children").checked;
    STATE.profile.allergies = [...document.querySelectorAll('input[name="allergy"]:checked')].map((x) => x.value);
    STATE.profile.dietary_preferences = [...document.querySelectorAll('input[name="diet"]:checked')].map((x) => x.value);
    STATE.profile.medical_conditions = [...document.querySelectorAll('input[name="condition"]:checked')].map((x) => x.value);
    updateProfileBanner();
    if (STATE.currentAnalysis) scanBarcode(STATE.currentAnalysis.product.barcode);
    document.querySelector('.tab-btn[data-tab="scan"]').click();
  });

  document.getElementById("btn-erase-privacy").addEventListener("click", async () => {
    const res = await apiFetch(`/api/v1/privacy/erase/${encodeURIComponent(STATE.profile.profile_id)}`, { method: "DELETE" });
    localStorage.clear();
    alert(res.compliance);
  });

  // Compare
  document.getElementById("btn-compare").addEventListener("click", async () => {
    const p1 = document.getElementById("cmp-prod-1").value;
    const p2 = document.getElementById("cmp-prod-2").value;
    const res = await apiFetch("/api/v1/compare", {
      method: "POST",
      body: JSON.stringify({ product_ids: [p1, p2], profile: STATE.profile }),
    });
    document.getElementById("compare-output").innerHTML = res.comparisons.map((c) => `
      <div class="item-card ${c.product_id === res.recommended_winner.product_id ? "sev-good" : "sev-moderate"}">
        ${c.product_id === res.recommended_winner.product_id ? '<span class="pill pill-green">RECOMMENDED MATCH</span>' : ""}
        <h3>${escapeHtml(c.name)}</h3>
        <p class="small muted">${escapeHtml(c.brand)} • ₹${c.price_inr}</p>
        <p><strong>Score:</strong> ${c.score}/100 (Grade ${c.letter_grade})</p>
        <p><strong>Profile Compatibility:</strong> ${escapeHtml(c.compatibility_status.toUpperCase())}</p>
        <p><strong>Risk Flags:</strong> ${c.risk_flag_count} • <strong>Misleading Claims:</strong> ${c.misleading_claims}</p>
        <p class="small"><strong>Allergens:</strong> ${c.allergens.length ? escapeHtml(c.allergens.join(", ")) : "None detected"}</p>
      </div>
    `).join("");
  });

  // Shelf / Cumulative Exposure
  document.getElementById("btn-add-shelf").addEventListener("click", () => {
    if (STATE.currentAnalysis && !STATE.shelfIds.includes(STATE.currentAnalysis.product.product_id)) {
      STATE.shelfIds.push(STATE.currentAnalysis.product.product_id);
      renderShelfChips();
      alert("Added to Pantry / Cosmetic Shelf.");
    }
  });
  document.getElementById("btn-load-demo-shelf").addEventListener("click", () => {
    STATE.shelfIds = ["prod_choco_cereal_01", "prod_diet_soda_04", "prod_serum_retinol_07", "prod_cleaner_bleach_12", "prod_cleaner_plant_13"];
    renderShelfChips();
  });
  document.getElementById("btn-analyze-shelf").addEventListener("click", async () => {
    const res = await apiFetch("/api/v1/shelf/exposure", {
      method: "POST",
      body: JSON.stringify({ product_ids: STATE.shelfIds, profile: STATE.profile }),
    });
    const d = res.daily_estimates;
    document.getElementById("shelf-output").innerHTML = `
      <div class="item-card">
        <strong>Estimated Daily Cumulative Intake (${res.products_analyzed} items):</strong><br/>
        Sugar: ${d.sugar_g}g / ${d.sugar_target_g}g (${d.sugar_pct_of_limit}%) •
        Sodium: ${d.sodium_mg}mg / ${d.sodium_target_mg}mg (${d.sodium_pct_of_limit}%) •
        Caffeine: ${d.caffeine_mg_est}mg / ${d.caffeine_target_mg}mg
      </div>
      ${res.exposure_alerts.map((a) => `<div class="item-card sev-${escapeHtml(a.severity)}"><strong>${escapeHtml(a.metric.toUpperCase())}:</strong> ${escapeHtml(a.message)} <span class="muted small">(${escapeHtml(a.source)})</span></div>`).join("")}
      ${res.cross_product_interactions.map((i) => `<div class="item-card sev-${escapeHtml(i.severity)}"><strong>${escapeHtml(i.title)}</strong><p class="small">${escapeHtml(i.hazard_summary)} ${escapeHtml(i.exposure_risk_context)}</p></div>`).join("")}
    `;
  });

  // Grounded RAG Assistant
  document.querySelectorAll(".rag-sample").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.getElementById("rag-input").value = chip.textContent;
      document.getElementById("btn-rag-ask").click();
    });
  });
  document.getElementById("btn-rag-ask").addEventListener("click", async () => {
    const q = document.getElementById("rag-input").value.trim();
    if (!q) return;
    const res = await apiFetch("/api/v1/assistant/ask", {
      method: "POST",
      body: JSON.stringify({
        question: q,
        product_id: STATE.currentAnalysis ? STATE.currentAnalysis.product.product_id : null,
        profile: STATE.profile,
      }),
    });
    document.getElementById("rag-output").innerHTML = `
      <div class="item-card sev-good">
        <div class="badge-row">
          <span class="pill pill-green">${res.grounded ? "GROUNDED IN VERIFIED KB" : "INSUFFICIENT EVIDENCE"}</span>
          <span class="pill">KB v${escapeHtml(res.kb_version)}</span>
        </div>
        <p style="white-space: pre-line">${escapeHtml(res.answer)}</p>
        ${res.citations.length ? `<p class="small muted"><strong>Citations:</strong> ${res.citations.map((c) => `${escapeHtml(c.authority)}: ${escapeHtml(c.title)} (${c.year})`).join(" • ")}</p>` : ""}
        <p class="small muted"><em>${escapeHtml(res.disclaimer)}</em></p>
      </div>
    `;
  });

  // Crowdsourcing Form
  document.getElementById("crowdsource-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const res = await apiFetch("/api/v1/crowdsource/product", {
      method: "POST",
      body: JSON.stringify({
        barcode: document.getElementById("cs-barcode").value,
        product_name: document.getElementById("cs-name").value,
        brand: document.getElementById("cs-brand").value,
        category: document.getElementById("cs-cat").value,
        ingredients_text: document.getElementById("cs-ingredients").value,
        front_photo_ref: "attached_front.jpg",
        back_photo_ref: "attached_back.jpg",
        barcode_photo_ref: "attached_barcode.jpg",
      }),
    });
    document.getElementById("crowdsource-status").textContent = `${res.message} (ID: ${res.submission.submission_id})`;
    e.target.reset();
  });

  // Offline / Online indicator
  window.addEventListener("offline", () => {
    const el = document.getElementById("offline-indicator");
    el.textContent = "Offline Mode • Serving Cached Scans";
    el.className = "pill pill-amber";
  });
  window.addEventListener("online", () => {
    const el = document.getElementById("offline-indicator");
    el.textContent = "Online • Offline Cache Ready";
    el.className = "pill pill-green";
  });
}

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js").catch(() => {});
}

document.addEventListener("DOMContentLoaded", () => {
  updateProfileBanner();
  syncProfileFormFromState();
  setupEventListeners();
  loadInitialData();
});
