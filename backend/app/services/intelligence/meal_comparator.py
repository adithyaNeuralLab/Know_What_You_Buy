"""Restaurant & Packaged-Food vs. Indian Homemade Alternatives Comparator."""
from __future__ import annotations

from typing import Any, Dict, List

from app.models.schemas import ProductRecord

BENCHMARK_MEALS: Dict[str, List[Dict[str, Any]]] = {
    "breakfast_cereal": [
        {
            "name": "Homemade Vegetable Poha with Peanuts (1 bowl / 150g)",
            "type": "indian_homemade",
            "energy_kcal": 240,
            "sugar_g": 2.5,
            "sodium_mg": 280,
            "fiber_g": 4.2,
            "protein_g": 6.8,
            "nova_group": 1,
            "est_cost_inr": 22.0,
            "why_notable": "Minimally processed, zero artificial dyes/preservatives, far lower added sugar.",
        },
        {
            "name": "Homemade Savory Oats Upma / Dalia (1 bowl / 150g)",
            "type": "indian_homemade",
            "energy_kcal": 215,
            "sugar_g": 1.8,
            "sodium_mg": 240,
            "fiber_g": 6.5,
            "protein_g": 8.4,
            "nova_group": 1,
            "est_cost_inr": 25.0,
            "why_notable": "High beta-glucan fiber, low glycemic load, diabetes-friendly.",
        },
        {
            "name": "Cafe Pancakes with Chocolate Syrup (Restaurant Serving)",
            "type": "restaurant_meal",
            "energy_kcal": 510,
            "sugar_g": 36.0,
            "sodium_mg": 690,
            "fiber_g": 1.8,
            "protein_g": 8.0,
            "nova_group": 4,
            "est_cost_inr": 260.0,
            "why_notable": "Higher refined carbohydrate and free-sugar load than even packaged cereal.",
        },
    ],
    "beverage": [
        {
            "name": "Homemade Fresh Nimbu Pani / Jeera Shikanji (250ml, no sugar)",
            "type": "indian_homemade",
            "energy_kcal": 12,
            "sugar_g": 0.5,
            "sodium_mg": 95,
            "fiber_g": 0.2,
            "protein_g": 0.1,
            "nova_group": 1,
            "est_cost_inr": 8.0,
            "why_notable": "Natural Vitamin C hydration with zero synthetic preservatives, dyes, or artificial sweeteners.",
        },
        {
            "name": "Restaurant Sweetened Iced Tea / Cold Coffee (300ml)",
            "type": "restaurant_meal",
            "energy_kcal": 220,
            "sugar_g": 29.0,
            "sodium_mg": 140,
            "fiber_g": 0.0,
            "protein_g": 3.5,
            "nova_group": 3,
            "est_cost_inr": 190.0,
            "why_notable": "Often exceeds WHO's entire 25g ideal daily free-sugar cap in one glass.",
        },
    ],
    "snacks": [
        {
            "name": "Roasted Chana + Spiced Makhana (50g)",
            "type": "indian_homemade",
            "energy_kcal": 175,
            "sugar_g": 1.2,
            "sodium_mg": 140,
            "fiber_g": 6.8,
            "protein_g": 9.5,
            "nova_group": 1,
            "est_cost_inr": 18.0,
            "why_notable": "Zero industrial trans fat, zero palm oil, high satiety protein & fiber.",
        },
        {
            "name": "Fast-Food Bakery Puff / Samosa (1 large piece)",
            "type": "restaurant_meal",
            "energy_kcal": 340,
            "sugar_g": 2.0,
            "sodium_mg": 580,
            "fiber_g": 2.4,
            "protein_g": 5.5,
            "nova_group": 3,
            "est_cost_inr": 45.0,
            "why_notable": "High refined flour and reused frying/shortening fat content.",
        },
    ],
}


def compare_with_homemade_and_restaurant(product: ProductRecord) -> Dict[str, Any]:
    """Compare a packaged food product against Indian homemade staples and restaurant meals."""
    refs = BENCHMARK_MEALS.get(product.sub_category, BENCHMARK_MEALS["snacks"])
    pkg_nutr = product.nutrition
    packaged_summary = {
        "name": product.name,
        "type": "packaged_product",
        "energy_kcal": pkg_nutr.energy_kcal if pkg_nutr else None,
        "sugar_g": pkg_nutr.total_sugar_g if pkg_nutr else None,
        "sodium_mg": pkg_nutr.sodium_mg if pkg_nutr else None,
        "fiber_g": pkg_nutr.fiber_g if pkg_nutr else None,
        "protein_g": pkg_nutr.protein_g if pkg_nutr else None,
        "price_inr": product.price_inr,
    }
    return {
        "packaged_product": packaged_summary,
        "comparisons": refs,
        "takeaway": (
            f"Comparing {product.name} against traditional Indian homemade staples highlights "
            "differences in processing (NOVA), added sugar, sodium, and cost per serving."
        ),
    }
