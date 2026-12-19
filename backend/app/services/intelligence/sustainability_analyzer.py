"""Sustainability Footprint Analyzer."""
from __future__ import annotations

from typing import Any, Dict, List

from app.models.schemas import ParsedIngredient, ProductRecord


def analyze_sustainability_footprint(
    product: ProductRecord,
    parsed_ingredients: List[ParsedIngredient],
) -> Dict[str, Any]:
    """Evaluate packaging recyclability, plastic intensity, water/carbon footprint, biodegradability, and eco certs."""
    sust = product.sustainability or {}
    eco_flags: List[str] = []
    certifications: List[str] = []
    score = 70

    # Carbon footprint tier
    carbon_tier = str(sust.get("carbon_footprint_tier", "moderate"))
    carbon_adj = {"very_low": 15, "low": 10, "moderate": 0, "moderate_high": -10, "high": -18}.get(carbon_tier, 0)
    score += carbon_adj

    # Packaging recyclability & plastic usage
    recyclable = sust.get("packaging_recyclable")
    if recyclable is True:
        score += 10
        certifications.append("Recyclable Packaging")
    elif recyclable is False:
        score -= 12
        eco_flags.append("Multi-layer / non-recyclable plastic packaging")

    # Microplastics
    has_microplastic = sust.get("microplastic_free") is False or any(
        p.entry and "microplastic" in p.entry.sustainability_flags for p in parsed_ingredients
    )
    if has_microplastic:
        score -= 22
        eco_flags.append("Contains persistent synthetic microplastics")

    # Palm oil & deforestation risk
    if sust.get("palm_oil_free") is False and not sust.get("rspo_certified"):
        score -= 12
        eco_flags.append("Contains non-RSPO-certified palm oil (deforestation risk)")
    elif sust.get("rspo_certified"):
        certifications.append("RSPO / Deforestation-Free Verified")

    # Biodegradability & aquatic toxicity
    if sust.get("biodegradable") is True:
        score += 10
        certifications.append("Readily Biodegradable")
    elif any(p.entry and ("aquatic_toxicity" in p.entry.sustainability_flags or "aquatic_coral_toxicity" in p.entry.sustainability_flags) for p in parsed_ingredients):
        score -= 14
        eco_flags.append("Aquatic / marine ecosystem toxicity concern")

    if sust.get("cruelty_free") is True:
        score += 5
        certifications.append("Cruelty-Free")

    # Estimated relative water footprint tier
    cids = {p.canonical_id for p in parsed_ingredients if p.canonical_id}
    if "ing_milk_solids" in cids or "ing_cocoa_solids" in cids:
        water_footprint = "moderate_high"
    elif "ing_whole_oats" in cids or product.category == "household":
        water_footprint = "low"
    else:
        water_footprint = "moderate"

    final_score = max(0, min(100, score))
    eco_grade = "A" if final_score >= 85 else ("B" if final_score >= 70 else ("C" if final_score >= 50 else ("D" if final_score >= 30 else "E")))

    return {
        "sustainability_score": final_score,
        "eco_grade": eco_grade,
        "carbon_footprint_tier": carbon_tier,
        "water_footprint_tier": water_footprint,
        "packaging_recyclable": recyclable,
        "plastic_usage_risk": "low" if recyclable else "high",
        "microplastic_free": not has_microplastic,
        "verified_certifications": certifications,
        "environmental_flags": eco_flags,
    }
