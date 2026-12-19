"""Cumulative Daily Exposure Tracker (Pantry & Cosmetic Shelf) + Cross-Product Interactions."""
from __future__ import annotations

from typing import Any, Dict, List, Set

from app.models.schemas import ProductRecord, UserProfile
from app.services.normalization_engine import parse_and_normalize_ingredients
from app.services.risk_engine import detect_interactions


def analyze_shelf_exposure(
    products: List[ProductRecord],
    profile: UserProfile,
) -> Dict[str, Any]:
    """Aggregate cumulative daily sugar, sodium, additive exposures and cross-product interactions."""
    total_sugar_g = 0.0
    total_sodium_mg = 0.0
    total_caffeine_mg_est = 0.0
    additive_hits: Dict[str, int] = {}
    all_canonical_ids: Set[str] = set()
    domains_present: Set[str] = set()

    for prod in products:
        domains_present.add(prod.category)
        parsed = parse_and_normalize_ingredients(prod.ingredients_raw)
        if prod.nutrition:
            # Estimate 1 typical daily serving (half of 100g for dense cereal/snacks, full serving for beverages)
            portion_factor = 1.0 if prod.sub_category == "beverage" else 0.5
            total_sugar_g += prod.nutrition.total_sugar_g * portion_factor
            total_sodium_mg += prod.nutrition.sodium_mg * portion_factor

        for p in parsed:
            if not p.entry:
                continue
            cid = p.entry.canonical_id
            all_canonical_ids.add(cid)
            if cid == "ing_caffeine":
                total_caffeine_mg_est += 80.0
            if p.entry.e_number or p.entry.nova_marker == 4:
                additive_hits[p.entry.canonical_name] = additive_hits.get(p.entry.canonical_name, 0) + 1

    # Daily reference caps personalized by profile
    sugar_cap_g = 25.0 if ("diabetes" in profile.medical_conditions or profile.age_group in ("child", "infant")) else 50.0
    sodium_cap_mg = 1500.0 if "hypertension" in profile.medical_conditions else 2000.0
    caffeine_cap_mg = 200.0 if profile.is_pregnant_or_lactating else (0.0 if profile.age_group in ("infant", "child") else 400.0)

    exposure_alerts: List[Dict[str, Any]] = []
    if total_sugar_g > sugar_cap_g:
        exposure_alerts.append({
            "metric": "free_sugar",
            "severity": "high",
            "message": f"Estimated cumulative sugar ({total_sugar_g:.1f}g) exceeds your personalized daily target ({sugar_cap_g:.0f}g/day).",
            "source": "WHO Free Sugars Guideline",
        })
    if total_sodium_mg > sodium_cap_mg:
        exposure_alerts.append({
            "metric": "sodium",
            "severity": "high",
            "message": f"Estimated cumulative sodium ({total_sodium_mg:.0f}mg) exceeds your daily target ({sodium_cap_mg:.0f}mg/day).",
            "source": "WHO / AHA Sodium Guideline",
        })
    if total_caffeine_mg_est > 0 and (caffeine_cap_mg == 0 or total_caffeine_mg_est > caffeine_cap_mg):
        exposure_alerts.append({
            "metric": "caffeine",
            "severity": "high",
            "message": f"Estimated cumulative caffeine ({total_caffeine_mg_est:.0f}mg) exceeds your safe cap ({caffeine_cap_mg:.0f}mg/day).",
            "source": "EFSA / ACOG Caffeine Safety Assessment",
        })

    repeated_additives = {k: v for k, v in additive_hits.items() if v >= 2}
    for name, count in repeated_additives.items():
        exposure_alerts.append({
            "metric": "repeated_additive",
            "severity": "moderate",
            "message": f"Cumulative Additive Alert: '{name}' appears in {count} items on your shelf/history.",
            "source": "EFSA / JECFA Aggregate Exposure Principle",
        })

    # Cross-product ingredient interactions (e.g. Retinol serum + Glycolic Acid toner, or Bleach + Citric Acid spray!)
    cross_interactions = [f.to_dict() for f in detect_interactions(all_canonical_ids, domain=None)]

    return {
        "products_analyzed": len(products),
        "daily_estimates": {
            "sugar_g": round(total_sugar_g, 1),
            "sugar_target_g": sugar_cap_g,
            "sugar_pct_of_limit": round((total_sugar_g / max(1.0, sugar_cap_g)) * 100.0, 1),
            "sodium_mg": round(total_sodium_mg, 1),
            "sodium_target_mg": sodium_cap_mg,
            "sodium_pct_of_limit": round((total_sodium_mg / max(1.0, sodium_cap_mg)) * 100.0, 1),
            "caffeine_mg_est": round(total_caffeine_mg_est, 1),
            "caffeine_target_mg": caffeine_cap_mg,
        },
        "repeated_additives": repeated_additives,
        "exposure_alerts": exposure_alerts,
        "cross_product_interactions": cross_interactions,
    }
