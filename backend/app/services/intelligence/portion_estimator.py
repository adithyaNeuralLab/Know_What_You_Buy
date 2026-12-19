"""AI-Based Portion-Size Estimator (Household Measures & Image Area Ratio Scaling)."""
from __future__ import annotations

from typing import Any, Dict, Optional

from app.models.schemas import NutritionFacts

HOUSEHOLD_MEASURE_GRAMS: Dict[str, float] = {
    "katori_small": 100.0,
    "katori_medium": 150.0,
    "bowl_cereal": 45.0,
    "cup_250ml": 250.0,
    "glass_200ml": 200.0,
    "can_330ml": 330.0,
    "biscuit_piece": 12.0,
    "tablespoon": 15.0,
    "teaspoon": 5.0,
    "handful_snack": 30.0,
    "bar_single": 40.0,
}


def estimate_portion_nutrition(
    nutrition_per_100g: NutritionFacts,
    measure: Optional[str] = None,
    quantity: float = 1.0,
    grams_override: Optional[float] = None,
    pack_total_grams: Optional[float] = None,
    image_consumed_fraction: Optional[float] = None,
) -> Dict[str, Any]:
    """Calculate exact consumed nutrition from household measures or visual pack fraction."""
    if grams_override is not None and grams_override > 0:
        consumed_g = float(grams_override)
        method = "explicit_grams"
    elif pack_total_grams and image_consumed_fraction is not None:
        frac = max(0.05, min(1.0, float(image_consumed_fraction)))
        consumed_g = round(float(pack_total_grams) * frac, 1)
        method = "visual_image_pack_fraction"
    elif measure and measure.lower() in HOUSEHOLD_MEASURE_GRAMS:
        consumed_g = round(HOUSEHOLD_MEASURE_GRAMS[measure.lower()] * max(0.1, float(quantity)), 1)
        method = f"household_measure:{measure.lower()}"
    else:
        consumed_g = round(nutrition_per_100g.serving_size_g * max(0.1, float(quantity)), 1)
        method = "label_serving_size"

    scale = consumed_g / 100.0
    consumed_nutrients = {
        "energy_kcal": round(nutrition_per_100g.energy_kcal * scale, 1),
        "total_sugar_g": round(nutrition_per_100g.total_sugar_g * scale, 1),
        "added_sugar_g": round(nutrition_per_100g.added_sugar_g * scale, 1),
        "sodium_mg": round(nutrition_per_100g.sodium_mg * scale, 1),
        "saturated_fat_g": round(nutrition_per_100g.saturated_fat_g * scale, 1),
        "trans_fat_g": round(nutrition_per_100g.trans_fat_g * scale, 2),
        "fiber_g": round(nutrition_per_100g.fiber_g * scale, 1),
        "protein_g": round(nutrition_per_100g.protein_g * scale, 1),
    }

    return {
        "estimation_method": method,
        "estimated_consumed_grams": consumed_g,
        "consumed_nutrition": consumed_nutrients,
        "who_daily_impact": {
            "added_sugar_pct_of_25g": round((consumed_nutrients["added_sugar_g"] / 25.0) * 100.0, 1),
            "sodium_pct_of_2000mg": round((consumed_nutrients["sodium_mg"] / 2000.0) * 100.0, 1),
        },
        "supported_measures": sorted(HOUSEHOLD_MEASURE_GRAMS.keys()),
    }
