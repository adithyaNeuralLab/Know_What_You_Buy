"""Test Suite 02: Risk Flagging, NOVA Classification, Transparent Scoring, Personalization & Claims."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.data.knowledge_base import get_knowledge_base
from app.data.products_catalog import find_product_by_id
from app.models.schemas import UserProfile
from app.services.analysis_orchestrator import analyze_product_complete, compare_products
from app.services.claims_detector import verify_front_of_pack_claims
from app.services.cumulative_exposure import analyze_shelf_exposure
from app.services.intelligence.nova_classifier import classify_nova_processing
from app.services.normalization_engine import parse_and_normalize_ingredients


class TestScoringRiskPersonalization(unittest.TestCase):
    def test_every_kb_entry_has_citations_and_valid_evidence_level(self) -> None:
        kb = get_knowledge_base()
        self.assertGreaterEqual(len(kb), 40)
        for entry in kb:
            self.assertGreaterEqual(len(entry.citations), 1, f"Missing citation: {entry.canonical_id}")
            self.assertIn(entry.evidence_level, ("strong", "moderate", "limited"))

    def test_titanium_dioxide_route_of_exposure_distinction(self) -> None:
        cereal = find_product_by_id("prod_choco_cereal_01")
        sunscreen = find_product_by_id("prod_sunscreen_mineral_09")
        assert cereal and sunscreen

        cereal_res = analyze_product_complete(cereal, UserProfile(jurisdiction="EU"))
        sun_res = analyze_product_complete(sunscreen, UserProfile(jurisdiction="EU"))

        self.assertIn("Titanium Dioxide", " ".join(f["title"] for f in cereal_res["risk_flags"]))
        self.assertNotIn("Titanium Dioxide", " ".join(f["title"] for f in sun_res["risk_flags"]))
        self.assertGreater(sun_res["score"]["score"], 85)

    def test_nova_classifier_groups_1_to_4(self) -> None:
        g1 = classify_nova_processing("Whole Grain Rolled Oats (100%)", parse_and_normalize_ingredients("Whole Grain Rolled Oats (100%)"))
        self.assertEqual(g1["nova_group"], 1)

        g2 = classify_nova_processing("Extra Virgin Olive Oil", parse_and_normalize_ingredients("Extra Virgin Olive Oil"))
        self.assertEqual(g2["nova_group"], 2)

        g3 = classify_nova_processing("Tomatoes, Olive Oil, Sea Salt", parse_and_normalize_ingredients("Tomatoes, Olive Oil, Sea Salt"))
        self.assertEqual(g3["nova_group"], 3)

        g4 = classify_nova_processing(
            "Wheat Flour, Sugar, Maltodextrin, Soy Lecithin (E322), Artificial Flavour",
            parse_and_normalize_ingredients("Wheat Flour, Sugar, Maltodextrin, Soy Lecithin (E322), Artificial Flavour"),
        )
        self.assertEqual(g4["nova_group"], 4)

    def test_pregnancy_diabetes_hypertension_and_allergy_personalization(self) -> None:
        serum = find_product_by_id("prod_serum_retinol_07")
        cereal = find_product_by_id("prod_choco_cereal_01")
        biscuit = find_product_by_id("prod_biscuit_transfat_06")
        assert serum and cereal and biscuit

        preg = analyze_product_complete(serum, UserProfile(is_pregnant_or_lactating=True))
        self.assertFalse(preg["personalization"]["compatible"])
        self.assertEqual(preg["personalization"]["compatibility_status"], "avoid")
        self.assertGreaterEqual(len([f for f in preg["risk_flags"] if f["flag_type"] == "interaction"]), 2)

        diab_htn = analyze_product_complete(biscuit, UserProfile(medical_conditions=["diabetes", "hypertension"]))
        titles = " ".join(a["title"] for a in diab_htn["personalization"]["personalized_alerts"])
        self.assertIn("Diabetes", titles)
        self.assertIn("Hypertension", titles)

        # Peanut allergy must exclude peanut-containing oats from alternatives
        peanut_res = analyze_product_complete(cereal, UserProfile(allergies=["peanut"]))
        alt_ids = [a["product_id"] for a in peanut_res["alternatives"]["alternatives"]]
        self.assertNotIn("prod_oat_cereal_02", alt_ids)
        self.assertIn("prod_oat_plain_03", alt_ids)
        for alt in peanut_res["alternatives"]["alternatives"]:
            self.assertFalse(alt["sponsored"])

    def test_greenwashing_claims_and_comparison_and_shelf_interactions(self) -> None:
        serum = find_product_by_id("prod_serum_retinol_07")
        soda = find_product_by_id("prod_diet_soda_04")
        bleach = find_product_by_id("prod_cleaner_bleach_12")
        plant_spray = find_product_by_id("prod_cleaner_plant_13")
        oats = find_product_by_id("prod_oat_plain_03")
        cereal = find_product_by_id("prod_choco_cereal_01")
        assert serum and soda and bleach and plant_spray and oats and cereal

        serum_audit = verify_front_of_pack_claims(serum, parse_and_normalize_ingredients(serum.ingredients_raw))
        vmap = {c["claim"]: c["verdict"] for c in serum_audit["claim_verdicts"]}
        self.assertEqual(vmap["Paraben-Free"], "contradicted")
        self.assertEqual(vmap["Clean Beauty"], "misleading")

        soda_audit = verify_front_of_pack_claims(soda, parse_and_normalize_ingredients(soda.ingredients_raw))
        self.assertEqual({c["claim"]: c["verdict"] for c in soda_audit["claim_verdicts"]}["Sugar-Free"], "misleading")

        cmp_res = compare_products([cereal, oats], UserProfile())
        self.assertEqual(cmp_res["recommended_winner"]["product_id"], "prod_oat_plain_03")

        shelf = analyze_shelf_exposure([bleach, plant_spray], UserProfile())
        self.assertIn("int_bleach_acid", [i["flag_id"] for i in shelf["cross_product_interactions"]])


if __name__ == "__main__":
    unittest.main()
