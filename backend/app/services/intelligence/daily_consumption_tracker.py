"""Personalized Daily Consumption Tracker (Actual Portions + ADI mg/kg Tracking)."""
from __future__ import annotations

from typing import Any, Dict, List

from app.models.schemas import ProductRecord, UserProfile
from app.services.normalization_engine import parse_and_normalize_ingredients


def track_daily_consumption(
    entries: List[Dict[str, Any]],
    profile: UserProfile,
    body_weight_kg: float = 65.0,
) -> Dict[str, Any]:
    """Estimate daily intake across scanned products with actual consumed grams/ml.

    Each entry expects: {"product": ProductRecord, "consumed_g": float, "meal": str}
    """
    totals = {
        "energy_kcal": 0.0,
        "total_sugar_g": 0.0,
        "added_sugar_g": 0.0,
        "sodium_mg": 0.0,
        "saturated_fat_g": 0.0,
        "trans_fat_g": 0.0,
        "fiber_g": 0.0,
        "protein_g": 0.0,
        "caffeine_mg_est": 0.0,
        "sodium_benzoate_mg_est": 0.0,
        "aspartame_mg_est": 0.0,
        "artificial_sweetener_exposures": 0,
        "preservative_exposures": 0,
    }

    item_breakdown: List[Dict[str, Any]] = []

    for row in entries:
        prod: ProductRecord = row["product"]
        consumed_g = float(row.get("consumed_g", 50.0))
        scale = consumed_g / 100.0
        parsed = parse_and_normalize_ingredients(prod.ingredients_raw)

        item_sugar = 0.0
        item_sodium = 0.0
        if prod.nutrition:
            totals["energy_kcal"] += prod.nutrition.energy_kcal * scale
            item_sugar = prod.nutrition.total_sugar_g * scale
            item_sodium = prod.nutrition.sodium_mg * scale
            totals["total_sugar_g"] += item_sugar
            totals["added_sugar_g"] += prod.nutrition.added_sugar_g * scale
            totals["sodium_mg"] += item_sodium
            totals["saturated_fat_g"] += prod.nutrition.saturated_fat_g * scale
            totals["trans_fat_g"] += prod.nutrition.trans_fat_g * scale
            totals["fiber_g"] += prod.nutrition.fiber_g * scale
            totals["protein_g"] += prod.nutrition.protein_g * scale

        cids = {p.canonical_id for p in parsed if p.canonical_id}
        if "ing_caffeine" in cids:
            totals["caffeine_mg_est"] += 32.0 * scale  # ~32mg/100ml standard caffeinated beverage
        if "ing_sodium_benzoate" in cids:
            totals["sodium_benzoate_mg_est"] += 15.0 * scale  # ~150mg/L typical upper bound
            totals["preservative_exposures"] += 1
        if "ing_aspartame" in cids:
            totals["aspartame_mg_est"] += 50.0 * scale  # ~50mg/100ml typical diet beverage
            totals["artificial_sweetener_exposures"] += 1

        item_breakdown.append({
            "product_id": prod.product_id,
            "name": prod.name,
            "meal": row.get("meal", "snack"),
            "consumed_g": consumed_g,
            "sugar_g": round(item_sugar, 1),
            "sodium_mg": round(item_sodium, 1),
        })

    # Personalized caps
    bw = max(10.0, float(body_weight_kg))
    limits = {
        "added_sugar_g": 20.0 if "diabetes" in profile.medical_conditions else (25.0 if profile.age_group in ("child", "infant") else 25.0),
        "sodium_mg": 1500.0 if "hypertension" in profile.medical_conditions else 2000.0,
        "saturated_fat_g": 20.0,
        "caffeine_mg": 200.0 if profile.is_pregnant_or_lactating else (0.0 if profile.age_group in ("child", "infant") else 400.0),
        "sodium_benzoate_adi_mg": round(5.0 * bw, 1),  # EFSA/JECFA 5 mg/kg bw/day
        "aspartame_adi_mg": round(40.0 * bw, 1),       # JECFA 40 mg/kg bw/day
    }

    alerts: List[Dict[str, str]] = []
    if totals["added_sugar_g"] > limits["added_sugar_g"]:
        alerts.append({"metric": "hidden_and_added_sugar", "severity": "high", "message": f"Daily added sugar ({totals['added_sugar_g']:.1f}g) exceeds your {limits['added_sugar_g']}g target."})
    if totals["sodium_mg"] > limits["sodium_mg"]:
        alerts.append({"metric": "sodium", "severity": "high", "message": f"Daily sodium ({totals['sodium_mg']:.0f}mg) exceeds your {limits['sodium_mg']:.0f}mg limit."})
    if totals["saturated_fat_g"] > limits["saturated_fat_g"]:
        alerts.append({"metric": "saturated_fat", "severity": "moderate", "message": f"Daily saturated fat ({totals['saturated_fat_g']:.1f}g) exceeds WHO 20g/day limit."})
    if totals["caffeine_mg_est"] > 0 and (limits["caffeine_mg"] == 0 or totals["caffeine_mg_est"] > limits["caffeine_mg"]):
        alerts.append({"metric": "caffeine", "severity": "high", "message": f"Estimated caffeine ({totals['caffeine_mg_est']:.0f}mg) exceeds your safe daily cap ({limits['caffeine_mg']:.0f}mg)."})
    if totals["sodium_benzoate_mg_est"] > limits["sodium_benzoate_adi_mg"] * 0.5:
        alerts.append({"metric": "preservative_adi", "severity": "moderate", "message": f"Estimated Sodium Benzoate ({totals['sodium_benzoate_mg_est']:.1f}mg) exceeds 50% of your weight-adjusted ADI ({limits['sodium_benzoate_adi_mg']}mg/day)."})

    return {
        "profile_name": profile.display_name,
        "body_weight_kg": bw,
        "items_logged": len(entries),
        "totals": {k: round(v, 2) if isinstance(v, float) else v for k, v in totals.items()},
        "personalized_limits": limits,
        "pct_of_limits": {
            "added_sugar_pct": round((totals["added_sugar_g"] / max(1.0, limits["added_sugar_g"])) * 100.0, 1),
            "sodium_pct": round((totals["sodium_mg"] / max(1.0, limits["sodium_mg"])) * 100.0, 1),
            "saturated_fat_pct": round((totals["saturated_fat_g"] / max(1.0, limits["saturated_fat_g"])) * 100.0, 1),
            "benzoate_adi_pct": round((totals["sodium_benzoate_mg_est"] / max(1.0, limits["sodium_benzoate_adi_mg"])) * 100.0, 1),
            "aspartame_adi_pct": round((totals["aspartame_mg_est"] / max(1.0, limits["aspartame_adi_mg"])) * 100.0, 1),
        },
        "alerts": alerts,
        "items": item_breakdown,
    }
