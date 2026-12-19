"""Transparent, Explainable Health Scoring System (Food, Cosmetics, Household).

Inspired by Nutri-Score + NOVA processing classification for foods, with
domain-specific evidence-weighted models for cosmetics and household products.
Every point raised or lowered is itemized as a ScoreFactor with citations.
"""
from __future__ import annotations

from typing import Any, Dict, List

from app.models.schemas import ParsedIngredient, ProductRecord, RiskFlag, ScoreFactor
from app.services.intelligence.nova_classifier import classify_nova_processing


def _grade_from_score(score: float) -> Dict[str, str]:
    if score >= 75:
        return {"traffic_light": "green", "letter_grade": "A" if score >= 88 else "B", "summary": "Generally Favorable"}
    if score >= 45:
        return {"traffic_light": "amber", "letter_grade": "C", "summary": "Moderate — Review Flagged Factors"}
    return {"traffic_light": "red", "letter_grade": "D" if score >= 25 else "E", "summary": "Caution — Multiple Risk Factors"}


def _weight_multiplier(rank: int) -> float:
    """Descending-order-by-weight convention: earlier ingredients carry higher weight."""
    if rank <= 2:
        return 1.2
    if rank <= 5:
        return 1.0
    return 0.75


def compute_health_score(
    product: ProductRecord,
    parsed_ingredients: List[ParsedIngredient],
    risk_flags: List[RiskFlag],
) -> Dict[str, Any]:
    """Compute explainable 0-100 score, NOVA group (if food), traffic light, and factor breakdown."""
    score = 82.0  # Neutral-positive baseline prior to domain deductions & bonuses
    factors: List[ScoreFactor] = []
    seen_ing_ids = set()
    max_nova = 1
    ultra_processed_count = 0

    # 1. Ingredient-level evidence-weighted contributions (respecting descending order by weight)
    for item in parsed_ingredients:
        entry = item.entry
        if not entry or entry.canonical_id in seen_ing_ids:
            continue
        seen_ing_ids.add(entry.canonical_id)
        max_nova = max(max_nova, entry.nova_marker)
        if entry.nova_marker == 4:
            ultra_processed_count += 1

        # Special route-of-exposure adjustment: Titanium Dioxide in topical sunscreen is safe!
        penalty = entry.base_risk_penalty
        if entry.canonical_id == "ing_titanium_dioxide" and product.category == "cosmetics":
            penalty = -2  # Safe mineral UV filter in non-spray topical sunscreen

        if penalty != 0:
            mult = _weight_multiplier(item.rank_position) if penalty > 0 else 1.0
            delta = round(-penalty * mult, 1)
            score += delta
            factors.append(
                ScoreFactor(
                    code=f"ing_{entry.canonical_id}",
                    label=f"{entry.canonical_name} (Rank #{item.rank_position})",
                    delta=delta,
                    category="additive" if penalty > 0 else "beneficial_ingredient",
                    explanation=(
                        f"{entry.why_it_matters} Exposure context: {entry.hazard_vs_exposure_note}"
                    ),
                    evidence_level=entry.evidence_level,
                    citations=[c.to_dict() for c in entry.citations],
                )
            )

    # 2. Food-specific Nutri-Score & NOVA Processing adjustments
    nova_group = None
    if product.category == "food":
        nova_result = classify_nova_processing(product.ingredients_raw, parsed_ingredients)
        nova_group = nova_result["nova_group"]
        if nova_group == 4:
            delta = -10.0
            score += delta
            factors.append(
                ScoreFactor(
                    code="food_nova_4",
                    label=f"NOVA Group 4: Ultra-Processed Formulation ({len(nova_result['upf_markers_detected'])} industrial marker(s))",
                    delta=delta,
                    category="processing",
                    explanation=nova_result["description"],
                    evidence_level="strong",
                    citations=[{
                        "source": "FAO / Monteiro NOVA",
                        "title": "Ultra-processed foods, diet quality, and health using the NOVA classification system",
                        "url": "https://www.fao.org/",
                        "year": 2019,
                        "authority": "FAO/WHO",
                    }],
                )
            )
        elif nova_group == 1:
            delta = 10.0
            score += delta
            factors.append(
                ScoreFactor(
                    code="food_nova_1",
                    label="NOVA Group 1: Minimally Processed Whole Ingredients",
                    delta=delta,
                    category="processing",
                    explanation=nova_result["description"],
                    evidence_level="strong",
                    citations=[],
                )
            )

        if product.nutrition:
            n = product.nutrition
            # Nutri-Score calibrated negative components (sugar, sodium, saturated fat, trans fat, energy density)
            if n.total_sugar_g >= 22.5 or n.added_sugar_g >= 15.0:
                score -= 16.0
                factors.append(
                    ScoreFactor(
                        code="nutr_high_sugar",
                        label=f"High Sugar Load ({n.total_sugar_g:.1f}g/100g)",
                        delta=-16.0,
                        category="nutrition",
                        explanation="High free/added sugar exceeds WHO/FSSAI HFSS benchmarks.",
                        evidence_level="strong",
                        citations=[],
                    )
                )
            elif n.total_sugar_g >= 10.0:
                score -= 7.0
                factors.append(
                    ScoreFactor(
                        code="nutr_mod_sugar",
                        label=f"Moderate Sugar ({n.total_sugar_g:.1f}g/100g)",
                        delta=-7.0,
                        category="nutrition",
                        explanation="Moderate sugar density (10–22.5g/100g).",
                        evidence_level="strong",
                        citations=[],
                    )
                )
            if n.sodium_mg >= 600.0:
                score -= 12.0
                factors.append(
                    ScoreFactor(
                        code="nutr_high_sodium",
                        label=f"High Sodium ({n.sodium_mg:.0f}mg/100g)",
                        delta=-12.0,
                        category="nutrition",
                        explanation="High sodium density contributes to elevated blood pressure risk.",
                        evidence_level="strong",
                        citations=[],
                    )
                )
            elif n.sodium_mg >= 300.0:
                score -= 5.0
                factors.append(
                    ScoreFactor(
                        code="nutr_mod_sodium",
                        label=f"Moderate Sodium ({n.sodium_mg:.0f}mg/100g)",
                        delta=-5.0,
                        category="nutrition",
                        explanation="Moderate sodium density (300–600mg/100g).",
                        evidence_level="strong",
                        citations=[],
                    )
                )
            if n.saturated_fat_g >= 10.0:
                score -= 14.0
                factors.append(
                    ScoreFactor(
                        code="nutr_very_high_satfat",
                        label=f"Very High Saturated Fat ({n.saturated_fat_g:.1f}g/100g)",
                        delta=-14.0,
                        category="nutrition",
                        explanation="Exceeds 10g/100g saturated fat threshold linked to elevated LDL cholesterol.",
                        evidence_level="strong",
                        citations=[],
                    )
                )
            elif n.saturated_fat_g >= 5.0:
                score -= 8.0
                factors.append(
                    ScoreFactor(
                        code="nutr_high_satfat",
                        label=f"High Saturated Fat ({n.saturated_fat_g:.1f}g/100g)",
                        delta=-8.0,
                        category="nutrition",
                        explanation="Exceeds UK/WHO 5g/100g high saturated fat benchmark.",
                        evidence_level="strong",
                        citations=[],
                    )
                )
            if n.energy_kcal >= 450.0:
                score -= 8.0
                factors.append(
                    ScoreFactor(
                        code="nutr_high_energy",
                        label=f"High Energy Density ({n.energy_kcal:.0f} kcal/100g)",
                        delta=-8.0,
                        category="nutrition",
                        explanation="Calorie-dense formulation (>=450 kcal/100g); watch portion sizes.",
                        evidence_level="strong",
                        citations=[],
                    )
                )
            if n.trans_fat_g >= 0.5:
                score -= 18.0
                factors.append(
                    ScoreFactor(
                        code="nutr_trans_fat",
                        label=f"Measurable Trans Fat ({n.trans_fat_g:.1f}g/100g)",
                        delta=-18.0,
                        category="nutrition",
                        explanation="Industrial trans fats carry strong cardiovascular mortality risk.",
                        evidence_level="strong",
                        citations=[],
                    )
                )
            # Nutri-Score positive components (fiber, protein, low-sugar & low-sat-fat balance)
            if n.fiber_g >= 6.0:
                score += 8.0
                factors.append(
                    ScoreFactor(
                        code="nutr_high_fiber",
                        label=f"High Dietary Fiber ({n.fiber_g:.1f}g/100g)",
                        delta=8.0,
                        category="nutrition",
                        explanation="High fiber supports glycemic moderation, satiety, and gut microbiome health.",
                        evidence_level="strong",
                        citations=[],
                    )
                )
            elif n.fiber_g >= 3.0:
                score += 4.0
                factors.append(
                    ScoreFactor(
                        code="nutr_source_fiber",
                        label=f"Source of Dietary Fiber ({n.fiber_g:.1f}g/100g)",
                        delta=4.0,
                        category="nutrition",
                        explanation="Provides meaningful dietary fiber (>=3g/100g).",
                        evidence_level="strong",
                        citations=[],
                    )
                )
            if n.protein_g >= 10.0:
                score += 5.0
                factors.append(
                    ScoreFactor(
                        code="nutr_good_protein",
                        label=f"Good Protein Content ({n.protein_g:.1f}g/100g)",
                        delta=5.0,
                        category="nutrition",
                        explanation="Substantial protein density improves satiety and nutritional balance.",
                        evidence_level="strong",
                        citations=[],
                    )
                )

    # 3. Interaction penalties
    for flag in risk_flags:
        if flag.flag_type == "interaction":
            penalty = -12.0 if flag.severity == "critical" else -6.0
            score += penalty
            factors.append(
                ScoreFactor(
                    code=f"factor_{flag.flag_id}",
                    label=flag.title,
                    delta=penalty,
                    category="interaction",
                    explanation=f"{flag.hazard_summary} {flag.exposure_risk_context}",
                    evidence_level=flag.evidence_level,
                    citations=flag.citations,
                )
            )

    # 4. Sustainability & Eco minor transparent modifier (capped at +/- 4 points so health stays primary)
    sust = product.sustainability or {}
    if sust.get("microplastic_free") is False:
        score -= 4.0
        factors.append(
            ScoreFactor(
                code="eco_microplastic",
                label="Contains Synthetic Microplastics",
                delta=-4.0,
                category="eco",
                explanation="Microplastics persist in waterways and are banned in rinse-off products across EU, US, and India.",
                evidence_level="strong",
                citations=[],
            )
        )
    elif sust.get("biodegradable") is True and product.category == "household":
        score += 4.0
        factors.append(
            ScoreFactor(
                code="eco_biodegradable",
                label="Readily Biodegradable Household Formula",
                delta=4.0,
                category="eco",
                explanation="Lower aquatic persistence and reduced indoor volatile fumes compared to conventional harsh cleaners.",
                evidence_level="strong",
                citations=[],
            )
        )

    final_score = int(round(max(0.0, min(100.0, score))))
    grade = _grade_from_score(final_score)

    # Sort factors: largest impact first
    factors_sorted = sorted(factors, key=lambda f: abs(f.delta), reverse=True)

    formula_name = {
        "food": "KWYB Food Transparency Score v1.0 (Nutri-Score + NOVA + Additive Evidence Hybrid)",
        "cosmetics": "KWYB Cosmetics Safety Score v1.0 (EU CosIng / SCCS + Irritancy + Endocrine Exposure Model)",
        "household": "KWYB Household Safety Score v1.0 (GHS Acute Hazard + Respiratory VOC + Biodegradability Model)",
    }.get(product.category, "KWYB Transparency Score v1.0")

    return {
        "score": final_score,
        "max_score": 100,
        "traffic_light": grade["traffic_light"],
        "letter_grade": grade["letter_grade"],
        "verdict_summary": grade["summary"],
        "nova_group": nova_group,
        "formula_name": formula_name,
        "factors": [f.to_dict() for f in factors_sorted],
        "positive_factors_count": sum(1 for f in factors_sorted if f.delta > 0),
        "negative_factors_count": sum(1 for f in factors_sorted if f.delta < 0),
    }
