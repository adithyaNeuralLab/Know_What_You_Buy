// Know What You Buy — E-Commerce Page Ingredient Detector (Prototype)
(function () {
  const bodyText = document.body ? document.body.innerText : "";
  const match = bodyText.match(/ingredients\s*[:\-]\s*([^\n]{20,600})/i);
  if (!match) return;

  const badge = document.createElement("div");
  badge.id = "kwyb-inline-badge";
  badge.style.cssText =
    "position:fixed;bottom:16px;right:16px;z-index:999999;background:#0f766e;color:#fff;padding:10px 14px;border-radius:10px;font:600 13px/1.4 sans-serif;box-shadow:0 6px 20px rgba(0,0,0,0.2);cursor:pointer;";
  badge.textContent = "KWYB: Ingredients Detected — Click to Score";
  badge.addEventListener("click", async () => {
    badge.textContent = "KWYB: Scoring via API...";
    try {
      const resp = await fetch("http://localhost:8000/api/v1/scan/ocr", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          raw_ocr_text: match[0],
          product_name: document.title.slice(0, 80),
          category: window.location.hostname.includes("nykaa") ? "cosmetics" : "food",
        }),
      });
      const data = await resp.json();
      const s = data.analysis.score;
      badge.textContent = `KWYB Score: ${s.score}/100 (Grade ${s.letter_grade}) • ${data.analysis.risk_flags.length} flag(s)`;
    } catch {
      badge.textContent = "KWYB: Start local API on :8000 to live-score";
    }
  });
  document.body.appendChild(badge);
})();
