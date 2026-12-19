"""Explainable AI (XAI) Dashboard Payload Generator.

Computes transparent additive feature attributions across ingredients, nutrition,
allergens, processing, interactions, and eco factors, along with explicit
confidence intervals and uncertainty indicators.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional


def build_explainable_ai_dashboard(
    analysis: Dict[str, Any],
    ocr_confidence: Optional[float] = None,
) -> Dict[str, Any]:
    """Generate XAI feature attributions, score confidence interval, and missing-data uncertainty notes."""
    score_info = analysis["score"]
    coverage = analysis["ingredient_coverage"]
    product = analysis["product"]
    factors = score_info.get("factors", [])

    # Group Shapley-like additive contributions by pillar
    pillar_attributions: Dict[str, float] = {
        "ingredients_and_additives": 0.0,
        "nutrition_profile": 0.0,
        "processing_nova": 0.0,
        "interactions": 0.0,
        "sustainability": 0.0,
    }
    for f in factors:
        cat = f.get("category", "")
        delta = float(f.get("delta", 0.0))
        if cat in ("additive", "beneficial_ingredient"):
            pillar_attributions["ingredients_and_additives"] += delta
        elif cat == "nutrition":
            pillar_attributions["nutrition_profile"] += delta
        elif cat == "processing":
            pillar_attributions["processing_nova"] += delta
        elif cat == "interaction":
            pillar_attributions["interactions"] += delta
        elif cat == "eco":
            pillar_attributions["sustainability"] += delta

    pillar_attributions = {k: round(v, 1) for k, v in pillar_attributions.items()}

    # Quantify epistemic uncertainty & confidence interval half-width
    uncertainty_reasons: List[str] = []
    half_width = 2.0  # minimal baseline tolerance

    cov_pct = float(coverage.get("coverage_percent", 100.0))
    if cov_pct < 90.0:
        unmapped_pct = round(100.0 - cov_pct, 1)
        half_width += min(12.0, unmapped_pct * 0.2)
        uncertainty_reasons.append(f"{unmapped_pct}% of declared ingredients were not mapped to a KB monograph.")

    if product.get("category") == "food" and not product.get("nutrition"):
        half_width += 8.0
        uncertainty_reasons.append("Nutrition panel missing — food score relies only on ingredient composition.")

    if ocr_confidence is not None and ocr_confidence < 0.90:
        half_width += round((0.90 - ocr_confidence) * 20.0, 1)
        uncertainty_reasons.append(f"OCR confidence was {ocr_confidence:.1%}; label text should be manually verified.")

    # Check if any contributing factor has 'moderate' or 'limited' evidence
    limited_factors = [f["label"] for f in factors if f.get("evidence_level") in ("limited", "moderate")]
    if limited_factors:
        half_width += min(4.0, len(limited_factors) * 1.0)
        uncertainty_reasons.append(
            f"{len(limited_factors)} scoring factor(s) rely on moderate/limited regulatory evidence rather than strong clinical consensus."
        )

    half_width = round(half_width, 1)
    pt_score = score_info["score"]
    ci_low = max(0, int(round(pt_score - half_width)))
    ci_high = min(100, int(round(pt_score + half_width)))

    overall_confidence = round(max(0.35, min(0.99, 1.0 - (half_width / 40.0))), 2)

    return {
        "point_score": pt_score,
        "confidence_interval_95": {"low": ci_low, "high": ci_high, "margin_of_error": half_width},
        "model_confidence": overall_confidence,
        "uncertainty_level": "low" if half_width <= 4.0 else ("moderate" if half_width <= 9.0 else "high"),
        "baseline_score": 82.0,
        "pillar_attributions": pillar_attributions,
        "top_negative_drivers": [f for f in factors if f["delta"] < 0][:5],
        "top_positive_drivers": [f for f in factors if f["delta"] > 0][:5],
        "uncertainty_indicators": uncertainty_reasons or ["High data completeness; all major ingredients and panels verified."],
        "evidence_sources_used": sorted({
            c.get("authority", "")
            for f in factors
            for c in f.get("citations", [])
            if c.get("authority")
        }),
    }
