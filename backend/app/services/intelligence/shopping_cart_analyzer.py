"""Nutrition Adequacy Analyzer & Smart Shopping Cart Analyzer."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.models.schemas import ProductRecord, UserProfile
from app.services.alternatives_engine import recommend_safer_alternatives
from app.services.normalization_engine import parse_and_normalize_ingredients
from app.services.personalization_engine import evaluate_personalization
from app.services.risk_engine import analyze_product_risks
from app.services.scoring_engine import compute_health_score


def analyze_basket_nutrition_adequacy(products: List[ProductRecord]) -> Dict[str, Any]:
    """Evaluate whether a collection of purchased food products provides a balanced nutritional profile."""
    foods = [p for p in products if p.category == "food" and p.nutrition]
    if not foods:
        return {
            "foods_evaluated": 0,
            "adequacy_score": None,
            "verdict": "No food products with nutrition panels in basket.",
            "metrics": {},
            "recommendations": [],
        }

    avg_protein = sum(p.nutrition.protein_g for p in foods) / len(foods)
    avg_fiber = sum(p.nutrition.fiber_g for p in foods) / len(foods)
    avg_sugar = sum(p.nutrition.total_sugar_g for p in foods) / len(foods)
    avg_sodium = sum(p.nutrition.sodium_mg for p in foods) / len(foods)
    avg_sat_fat = sum(p.nutrition.saturated_fat_g for p in foods) / len(foods)

    score = 70.0
    recs: List[str] = []

    if avg_fiber >= 6.0:
        score += 12
    else:
        score -= 10
        recs.append("Basket is low in dietary fiber (<6g/100g avg) — add whole grains, oats, pulses, or seeds.")

    if avg_protein >= 10.0:
        score += 12
    else:
        score -= 8
        recs.append("Basket protein density is modest — include lentils, dairy/tofu, nuts, or high-protein staples.")

    if avg_sugar > 15.0:
        score -= 18
        recs.append(f"High average sugar across basket ({avg_sugar:.1f}g/100g) — swap sweetened cereals/drinks for unsweetened staples.")
    else:
        score += 6

    if avg_sodium > 450.0:
        score -= 12
        recs.append(f"Elevated average sodium ({avg_sodium:.0f}mg/100g) — balance packaged snacks with fresh/low-sodium foods.")

    if avg_sat_fat > 6.0:
        score -= 10
        recs.append(f"High average saturated fat ({avg_sat_fat:.1f}g/100g) — reduce palm-oil-heavy baked snacks.")

    final_score = int(round(max(0.0, min(100.0, score))))
    verdict = "well_balanced" if final_score >= 75 else ("moderately_balanced" if final_score >= 50 else "nutritionally_imbalanced")

    return {
        "foods_evaluated": len(foods),
        "adequacy_score": final_score,
        "verdict": verdict,
        "metrics": {
            "avg_protein_g_per_100g": round(avg_protein, 1),
            "avg_fiber_g_per_100g": round(avg_fiber, 1),
            "avg_sugar_g_per_100g": round(avg_sugar, 1),
            "avg_sodium_mg_per_100g": round(avg_sodium, 1),
            "avg_saturated_fat_g_per_100g": round(avg_sat_fat, 1),
        },
        "recommendations": recs or ["Your basket achieves a balanced fiber, protein, sugar, and sodium profile."],
    }


def analyze_smart_shopping_cart(
    products: List[ProductRecord],
    profile: Optional[UserProfile] = None,
    budget_inr: Optional[float] = None,
) -> Dict[str, Any]:
    """Scan multiple cart items: overall cart health, duplicate ingredients, excess nutrients, budget swaps."""
    active_profile = profile or UserProfile()
    total_cost_inr = round(sum(p.price_inr for p in products), 2)
    scores: List[int] = []
    ingredient_counts: Dict[str, int] = {}
    swaps: List[Dict[str, Any]] = []
    item_summaries: List[Dict[str, Any]] = []

    projected_cost = total_cost_inr

    for prod in products:
        parsed = parse_and_normalize_ingredients(prod.ingredients_raw)
        flags, _ = analyze_product_risks(prod, parsed, jurisdiction=active_profile.jurisdiction)
        sc = compute_health_score(prod, parsed, flags)
        pers = evaluate_personalization(prod, parsed, active_profile)
        scores.append(sc["score"])

        seen_in_prod = set()
        for p in parsed:
            if p.entry and p.entry.canonical_name not in seen_in_prod:
                seen_in_prod.add(p.entry.canonical_name)
                ingredient_counts[p.entry.canonical_name] = ingredient_counts.get(p.entry.canonical_name, 0) + 1

        item_summaries.append({
            "product_id": prod.product_id,
            "name": prod.name,
            "price_inr": prod.price_inr,
            "score": sc["score"],
            "letter_grade": sc["letter_grade"],
            "compatible": pers["compatible"],
        })

        # Recommend budget-conscious healthier swaps for low-scoring or incompatible items
        if sc["score"] < 70 or not pers["compatible"]:
            alts = recommend_safer_alternatives(prod, sc["score"], active_profile, max_results=3)["alternatives"]
            for alt in alts:
                cost_delta = alt["price_inr"] - prod.price_inr
                if budget_inr is None or (projected_cost + cost_delta) <= budget_inr:
                    projected_cost = round(projected_cost + cost_delta, 2)
                    swaps.append({
                        "replace_product": prod.name,
                        "replace_score": sc["score"],
                        "recommended_product": alt["name"],
                        "recommended_score": alt["score"],
                        "score_gain": alt["score_delta"],
                        "price_delta_inr": round(cost_delta, 2),
                        "within_budget": True,
                    })
                    break

    duplicate_ingredients = {k: v for k, v in ingredient_counts.items() if v >= 2}
    adequacy = analyze_basket_nutrition_adequacy(products)
    cart_score = round(sum(scores) / max(1, len(scores)), 1)

    return {
        "cart_item_count": len(products),
        "overall_cart_health_score": cart_score,
        "total_cost_inr": total_cost_inr,
        "budget_inr": budget_inr,
        "within_budget": budget_inr is None or total_cost_inr <= budget_inr,
        "projected_cost_after_swaps_inr": projected_cost,
        "duplicate_ingredients_across_cart": duplicate_ingredients,
        "nutrition_adequacy": adequacy,
        "recommended_budget_swaps": swaps,
        "items": item_summaries,
    }
