"""Personalized Ingredient & Product Substitution Engine."""
from __future__ import annotations

from typing import Any, Dict, List

from app.models.schemas import ParsedIngredient, ProductRecord, UserProfile
from app.services.alternatives_engine import recommend_safer_alternatives

INGREDIENT_SWAP_RULES: Dict[str, Dict[str, str]] = {
    "ing_sugar": {"substitute": "Steviol Glycosides (Stevia) or Whole Fruit Sweetness", "benefit": "Reduces glycemic load and free sugar intake."},
    "ing_hfcs": {"substitute": "Unsweetened / Whole-Fruit-Sweetened Formulations", "benefit": "Avoids ultra-processed liquid fructose."},
    "ing_maltodextrin": {"substitute": "Whole Oat Fiber / Inulin", "benefit": "Dramatically lowers glycemic spike (essential for diabetes)."},
    "ing_palm_oil": {"substitute": "Cold-Pressed Groundnut / Olive / High-Oleic Sunflower Oil", "benefit": "Lower saturated fat and avoids non-RSPO deforestation risk."},
    "ing_partially_hydrogenated_oil": {"substitute": "Zero-Trans-Fat Unsaturated Plant Oils", "benefit": "Eliminates industrial trans fats linked to heart disease."},
    "ing_tartrazine": {"substitute": "Turmeric / Curcumin or Beta-Carotene Natural Color", "benefit": "Avoids synthetic azo dye hyperactivity warnings."},
    "ing_oxybenzone": {"substitute": "Non-Nano Zinc Oxide (Mineral UV Filter)", "benefit": "FDA GRASE status, reef-safe, pregnancy-friendly."},
    "ing_retinol": {"substitute": "Niacinamide (5%) + Bakuchiol / Azelaic Acid", "benefit": "Pregnancy-safe and gentle on sensitive/eczema-prone skin."},
    "ing_sls": {"substitute": "Coco-Glucoside or Sodium Cocoyl Isethionate", "benefit": "Cleanses effectively without stripping skin barrier lipids."},
    "ing_butylparaben": {"substitute": "Phenoxyethanol (<=1%) or Potassium Sorbate", "benefit": "Avoids long-chain paraben endocrine restrictions."},
    "ing_sodium_hypochlorite": {"substitute": "Citric Acid + Coco-Glucoside Plant Descaler", "benefit": "Eliminates corrosive chlorine fumes and bleach-mixing hazards."},
}


def suggest_personalized_substitutions(
    product: ProductRecord,
    parsed_ingredients: List[ParsedIngredient],
    current_score: int,
    profile: UserProfile,
) -> Dict[str, Any]:
    """Return both ingredient-level formulation swaps and product-level compatible alternatives."""
    ing_swaps: List[Dict[str, str]] = []
    seen = set()
    for p in parsed_ingredients:
        if p.entry and p.entry.canonical_id in INGREDIENT_SWAP_RULES and p.entry.canonical_id not in seen:
            seen.add(p.entry.canonical_id)
            rule = INGREDIENT_SWAP_RULES[p.entry.canonical_id]
            ing_swaps.append({
                "flagged_ingredient": p.entry.canonical_name,
                "recommended_substitute": rule["substitute"],
                "why_better": rule["benefit"],
            })

    product_swaps = recommend_safer_alternatives(product, current_score, profile, max_results=3)

    return {
        "ingredient_level_substitutions": ing_swaps,
        "product_level_alternatives": product_swaps["alternatives"],
        "editorial_policy": product_swaps["editorial_policy"],
    }
