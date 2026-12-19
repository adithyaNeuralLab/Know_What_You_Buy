"""Test Suite 04: Nutrition Intelligence, Daily Tracker, Portion Estimator, Smart Cart, Family List, Price & Formulation."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.data.products_catalog import find_product_by_id
from app.models.schemas import UserProfile
from app.services.intelligence.daily_consumption_tracker import track_daily_consumption
from app.services.intelligence.family_shopping import evaluate_family_shopping_list
from app.services.intelligence.formulation_tracker import detect_formulation_changes
from app.services.intelligence.meal_comparator import compare_with_homemade_and_restaurant
from app.services.intelligence.nutrition_intelligence import analyze_nutrition_intelligence, extract_nutrition_from_text
from app.services.intelligence.portion_estimator import estimate_portion_nutrition
from app.services.intelligence.price_intelligence import analyze_price_intelligence
from app.services.intelligence.shopping_cart_analyzer import analyze_basket_nutrition_adequacy, analyze_smart_shopping_cart


class TestNutritionCartConsumptionPrice(unittest.TestCase):
    def test_nutrition_text_extraction_and_who_icmr_fssai_benchmark(self) -> None:
        panel = (
            "Energy: 420 kcal, Protein: 6.5g, Carbohydrates: 72g, Total Sugar: 28g, "
            "Added Sugars: 25g, Total Fat: 11g, Saturated Fat: 6g, Trans Fat: 0.2g, "
            "Sodium: 550mg, Dietary Fibre: 2.5g, Calcium: 120mg, Iron: 3.8mg, Vitamin C: 15mg"
        )
        extracted = extract_nutrition_from_text(panel)
        self.assertEqual(extracted["energy_kcal"], 420.0)
        self.assertEqual(extracted["added_sugar_g"], 25.0)
        self.assertEqual(extracted["iron_mg"], 3.8)

        intel = analyze_nutrition_intelligence(raw_label_text=panel, serving_grams=100.0)
        self.assertIn("WHO", intel["authority_comparisons"])
        self.assertIn("ICMR_NIN", intel["authority_comparisons"])
        self.assertIn("FSSAI", intel["authority_comparisons"])
        self.assertTrue(len(intel["highlights"]) >= 1)

    def test_daily_consumption_tracker_and_portion_estimator(self) -> None:
        cereal = find_product_by_id("prod_choco_cereal_01")
        soda = find_product_by_id("prod_diet_soda_04")
        assert cereal and soda and cereal.nutrition

        port = estimate_portion_nutrition(cereal.nutrition, measure="bowl_cereal", quantity=2)
        self.assertEqual(port["estimated_consumed_grams"], 90.0)
        self.assertAlmostEqual(port["consumed_nutrition"]["total_sugar_g"], 30.2, places=0)

        tracker = track_daily_consumption(
            [
                {"product": cereal, "consumed_g": 80, "meal": "breakfast"},
                {"product": soda, "consumed_g": 330, "meal": "afternoon"},
            ],
            profile=UserProfile(display_name="Diabetic Adult", medical_conditions=["diabetes"]),
            body_weight_kg=60.0,
        )
        self.assertGreater(tracker["totals"]["added_sugar_g"], 20.0)
        self.assertIn("hidden_and_added_sugar", [a["metric"] for a in tracker["alerts"]])

    def test_smart_shopping_cart_adequacy_and_family_list(self) -> None:
        cereal = find_product_by_id("prod_choco_cereal_01")
        oats_nut = find_product_by_id("prod_oat_cereal_02")
        oats_plain = find_product_by_id("prod_oat_plain_03")
        serum = find_product_by_id("prod_serum_retinol_07")
        assert cereal and oats_nut and oats_plain and serum

        cart = analyze_smart_shopping_cart([cereal, serum], profile=UserProfile(), budget_inr=2000.0)
        self.assertGreaterEqual(len(cart["recommended_budget_swaps"]), 1)
        self.assertTrue(cart["within_budget"])

        adequacy = analyze_basket_nutrition_adequacy([oats_nut, oats_plain])
        self.assertEqual(adequacy["verdict"], "well_balanced")

        family = [
            UserProfile(display_name="Mom (Pregnant)", is_pregnant_or_lactating=True),
            UserProfile(display_name="Kid (Peanut Allergy)", age_group="child", allergies=["peanut"]),
        ]
        fam_res = evaluate_family_shopping_list([oats_plain, oats_nut, serum], family)
        self.assertIn(oats_plain.name, fam_res["safe_for_all_items"])
        conflict_names = {c["product_name"] for c in fam_res["family_conflicts"]}
        self.assertIn(oats_nut.name, conflict_names)
        self.assertIn(serum.name, conflict_names)

    def test_formulation_shrinkflation_price_and_homemade_comparison(self) -> None:
        diff = detect_formulation_changes(
            {
                "ingredients_raw": "Whole Grain Oats, Cocoa Solids, Sugar",
                "net_weight_g": 500,
                "price_inr": 250,
                "nutrition": {"total_sugar_g": 12.0, "protein_g": 12.0},
            },
            {
                "ingredients_raw": "Refined Wheat Flour, Sugar, Refined Palm Oil, Maltodextrin",
                "net_weight_g": 400,
                "price_inr": 250,
                "nutrition": {"total_sugar_g": 28.0, "protein_g": 6.0},
            },
        )
        self.assertTrue(diff["reformulation_detected"])
        self.assertTrue(diff["shrinkflation_detected"])
        self.assertEqual(diff["packaging_and_price"]["effective_unit_price_change_pct"], 25.0)

        price = analyze_price_intelligence(
            "Test Biscuits",
            current_price_inr=100,
            current_quantity_g_or_ml=80,
            claimed_mrp_inr=140,
            historical_records=[{"price_inr": 100, "quantity_g_or_ml": 100}],
        )
        self.assertTrue(price["shrinkflation_detected"])
        self.assertTrue(price["misleading_discount_detected"])

        cereal = find_product_by_id("prod_choco_cereal_01")
        assert cereal
        meal_cmp = compare_with_homemade_and_restaurant(cereal)
        self.assertTrue(any(m["type"] == "indian_homemade" for m in meal_cmp["comparisons"]))


if __name__ == "__main__":
    unittest.main()
