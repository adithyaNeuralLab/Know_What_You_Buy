"""Comprehensive automated verification suite for Know What You Buy."""
from __future__ import annotations

import json
import sys
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.data.knowledge_base import MEDICAL_DISCLAIMER, get_knowledge_base
from app.data.products_catalog import find_product_by_barcode, find_product_by_id
from app.models.schemas import UserProfile
from app.services.analysis_orchestrator import analyze_product_complete, compare_products
from app.services.barcode_service import lookup_barcode, validate_gtin_checksum
from app.services.claims_detector import verify_front_of_pack_claims
from app.services.crowdsourcing_service import erase_user_data, record_privacy_consent, submit_missing_product
from app.services.cumulative_exposure import analyze_shelf_exposure
from app.services.normalization_engine import parse_and_normalize_ingredients
from app.services.ocr_pipeline import run_ocr_pipeline
from app.services.rag_assistant import answer_grounded_question
from run_server import KwybHandler


class TestBarcodeAndOcr(unittest.TestCase):
    def test_gtin_checksum_validation(self) -> None:
        ok_ean13, fmt = validate_gtin_checksum("8901491101837")
        self.assertTrue(ok_ean13)
        self.assertEqual(fmt, "EAN-13")

        ok_upca, fmt2 = validate_gtin_checksum("012000161155")
        self.assertTrue(ok_upca)
        self.assertEqual(fmt2, "UPC-A")

        bad, msg = validate_gtin_checksum("8901491101830")
        self.assertFalse(bad)
        self.assertIn("Invalid", msg)

    def test_barcode_lookup_cache_sla(self) -> None:
        res = lookup_barcode("8901058851234", allow_live_remote=False)
        self.assertTrue(res["found"])
        self.assertTrue(res["cache_hit"])
        self.assertLess(res["latency_ms"], 3000.0)

    def test_ocr_isolation_and_chemical_spell_repair(self) -> None:
        noisy = (
            "PREMIUM BRAND!\n"
            "Ingredients: Refined Wheat Flour (45%), Sugar, S0dium Benz0ate (E2ll), "
            "Malt0dextrin, Tartrazlne (E102).\n"
            "Nutrition Facts per 100g: Energy 420 kcal. Best before 6 months."
        )
        out = run_ocr_pipeline(noisy, image_metadata={"blur_variance": 160.0, "glare_ratio": 0.05})
        self.assertTrue(out["header_detected"])
        self.assertNotIn("Nutrition Facts", out["isolated_raw_text"])
        self.assertIn("E211", out["repaired_ingredients_text"])
        self.assertIn("Sodium Benzoate", out["repaired_ingredients_text"])
        self.assertGreater(out["confidence_score"], 0.5)

    def test_ocr_low_quality_graceful_degradation(self) -> None:
        out = run_ocr_pipeline("blury txt ~~~ ###", image_metadata={"blur_variance": 25.0})
        self.assertTrue(out["needs_manual_correction"])
        self.assertIsNotNone(out["manual_correction_prompt"])


class TestNormalizationAndRisk(unittest.TestCase):
    def test_nested_ingredients_cas_and_enumbers(self) -> None:
        raw = "Whole Grain Oats (60%), Chocolate Coating (Sugar, Cocoa Solids, E322), 532-32-1"
        parsed = parse_and_normalize_ingredients(raw)
        ids = [p.canonical_id for p in parsed]
        self.assertIn("ing_whole_oats", ids)
        self.assertIn("ing_sugar", ids)
        self.assertIn("ing_soy_lecithin", ids)
        self.assertIn("ing_sodium_benzoate", ids)
        oats = next(p for p in parsed if p.canonical_id == "ing_whole_oats")
        self.assertEqual(oats.percentage, 60.0)
        self.assertEqual(oats.rank_position, 1)

    def test_titanium_dioxide_route_of_exposure_nuance(self) -> None:
        cereal = find_product_by_id("prod_choco_cereal_01")
        sunscreen = find_product_by_id("prod_sunscreen_mineral_09")
        assert cereal and sunscreen

        cereal_analysis = analyze_product_complete(cereal, UserProfile(jurisdiction="EU"))
        sunscreen_analysis = analyze_product_complete(sunscreen, UserProfile(jurisdiction="EU"))

        # Cereal (food) must flag E171 EU ban; topical sunscreen must NOT flag E171 food ban
        cereal_titles = " ".join(f["title"] for f in cereal_analysis["risk_flags"])
        sun_titles = " ".join(f["title"] for f in sunscreen_analysis["risk_flags"])
        self.assertIn("Titanium Dioxide", cereal_titles)
        self.assertNotIn("Titanium Dioxide", sun_titles)
        self.assertGreater(sunscreen_analysis["score"]["score"], 85)


class TestScoringPersonalizationAndClaims(unittest.TestCase):
    def test_personalization_pregnancy_retinol_and_diabetes(self) -> None:
        serum = find_product_by_id("prod_serum_retinol_07")
        cereal = find_product_by_id("prod_choco_cereal_01")
        assert serum and cereal

        preg_profile = UserProfile(display_name="Expectant Mom", is_pregnant_or_lactating=True)
        serum_res = analyze_product_complete(serum, preg_profile)
        self.assertFalse(serum_res["personalization"]["compatible"])
        self.assertEqual(serum_res["personalization"]["compatibility_status"], "avoid")

        # Retinol + AHA/BHA interaction must also be detected
        interaction_flags = [f for f in serum_res["risk_flags"] if f["flag_type"] == "interaction"]
        self.assertGreaterEqual(len(interaction_flags), 2)

        diab_profile = UserProfile(display_name="Diabetic Adult", medical_conditions=["diabetes"])
        cereal_res = analyze_product_complete(cereal, diab_profile)
        alert_titles = " ".join(a["title"] for a in cereal_res["personalization"]["personalized_alerts"])
        self.assertIn("Diabetes", alert_titles)

    def test_allergy_filters_safer_alternatives(self) -> None:
        cereal = find_product_by_id("prod_choco_cereal_01")
        assert cereal
        peanut_allergic = UserProfile(allergies=["peanut"])
        res = analyze_product_complete(cereal, peanut_allergic)
        # Alternatives MUST exclude prod_oat_cereal_02 (contains peanuts) and keep nut-free prod_oat_plain_03!
        alt_ids = [a["product_id"] for a in res["alternatives"]["alternatives"]]
        self.assertNotIn("prod_oat_cereal_02", alt_ids)
        self.assertIn("prod_oat_plain_03", alt_ids)
        for a in res["alternatives"]["alternatives"]:
            self.assertFalse(a["sponsored"])

    def test_greenwashing_claims_detector(self) -> None:
        serum = find_product_by_id("prod_serum_retinol_07")
        soda = find_product_by_id("prod_diet_soda_04")
        assert serum and soda

        serum_claims = verify_front_of_pack_claims(serum, parse_and_normalize_ingredients(serum.ingredients_raw))
        verdict_map = {c["claim"]: c["verdict"] for c in serum_claims["claim_verdicts"]}
        self.assertEqual(verdict_map["Paraben-Free"], "contradicted")
        self.assertEqual(verdict_map["Clean Beauty"], "misleading")

        # Diet soda says "Sugar-Free" but contains high-GI Maltodextrin -> misleading!
        soda_claims = verify_front_of_pack_claims(soda, parse_and_normalize_ingredients(soda.ingredients_raw))
        soda_map = {c["claim"]: c["verdict"] for c in soda_claims["claim_verdicts"]}
        self.assertEqual(soda_map["Sugar-Free"], "misleading")

    def test_compare_and_cumulative_shelf_exposure(self) -> None:
        p1 = find_product_by_id("prod_choco_cereal_01")
        p2 = find_product_by_id("prod_oat_plain_03")
        bleach = find_product_by_id("prod_cleaner_bleach_12")
        acid_spray = find_product_by_id("prod_cleaner_plant_13")
        assert p1 and p2 and bleach and acid_spray

        cmp_res = compare_products([p1, p2], UserProfile())
        self.assertEqual(cmp_res["recommended_winner"]["product_id"], "prod_oat_plain_03")

        shelf_res = analyze_shelf_exposure([p1, bleach, acid_spray], UserProfile(medical_conditions=["diabetes"]))
        # Bleach (Sodium Hypochlorite) + Eco Spray (Citric Acid) cross-product chlorine gas hazard!
        inter_ids = [i["flag_id"] for i in shelf_res["cross_product_interactions"]]
        self.assertIn("int_bleach_acid", inter_ids)


class TestRagCrowdsourcingAndPrivacy(unittest.TestCase):
    def test_rag_grounded_and_refusal(self) -> None:
        serum = find_product_by_id("prod_serum_retinol_07")
        ans = answer_grounded_question("Is this safe during pregnancy?", product=serum)
        self.assertTrue(ans["grounded"])
        self.assertIn("Retinol", ans["answer"])
        self.assertTrue(len(ans["citations"]) >= 1)
        self.assertEqual(ans["disclaimer"], MEDICAL_DISCLAIMER)

        ungrounded = answer_grounded_question("Does xyloquartzium-999 cure baldness?")
        self.assertFalse(ungrounded["grounded"])
        self.assertEqual(ungrounded["confidence"], "insufficient_evidence")

    def test_all_kb_entries_have_citations(self) -> None:
        for entry in get_knowledge_base():
            self.assertGreaterEqual(len(entry.citations), 1, f"{entry.canonical_id} missing citations")
            self.assertIn(entry.evidence_level, ("strong", "moderate", "limited"))

    def test_crowdsourcing_and_dpdp_gdpr_erasure(self) -> None:
        sub = submit_missing_product({
            "barcode": "8909999999999",
            "product_name": "Local Millet Cookies",
            "brand": "MilletCraft",
            "category": "food",
            "front_photo_ref": "front.jpg",
            "back_photo_ref": "back.jpg",
            "barcode_photo_ref": "code.jpg",
        })
        self.assertTrue(sub["accepted"])
        consent = record_privacy_consent("user_42", True, False)
        self.assertTrue(consent["consent_health_profile_processing"])
        erased = erase_user_data("user_42")
        self.assertTrue(erased["erased"])
        self.assertTrue(erased["previous_record_found"])


class TestHttpServerIntegration(unittest.TestCase):
    def test_live_http_endpoints(self) -> None:
        server = ThreadingHTTPServer(("127.0.0.1", 0), KwybHandler)
        port = server.server_address[1]
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                health = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(health["status"], "ok")

            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/v1/scan/barcode",
                data=json.dumps({"barcode": "8901058851234"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                body = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(body["lookup"]["found"])
                self.assertEqual(body["analysis"]["product"]["product_id"], "prod_choco_cereal_01")
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
