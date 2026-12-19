"""Test Suite 03: Product Authenticity, Expiry/Batch Tracking, Regulatory Compliance, Child Safety & Timeline."""
from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.data.products_catalog import find_product_by_id
from app.models.schemas import ProductRecord
from app.services.intelligence.authenticity_verifier import verify_product_authenticity
from app.services.intelligence.child_safety import assess_child_safety
from app.services.intelligence.expiry_batch_tracker import evaluate_batch_and_expiry
from app.services.intelligence.regulatory_compliance import check_regulatory_compliance
from app.services.intelligence.safety_timeline import build_product_safety_timeline
from app.services.normalization_engine import parse_and_normalize_ingredients


class TestAuthenticityExpiryComplianceChildSafety(unittest.TestCase):
    def test_authenticity_verified_vs_counterfeit_tampered(self) -> None:
        ref_today = date(2026, 12, 19)
        clean = verify_product_authenticity(
            barcode="8901491101837",
            batch_number="LOT2026A99",
            mfg_date="2026-09-01",
            expiry_date="2027-09-01",
            fssai_license="10012022000123",
            claimed_country_of_origin="India",
            qr_payload="https://verify.brand.in/8901491101837/SN001",
            visual_fingerprint="a1b2c3d4e5f60011",
            reference_visual_fingerprint="a1b2c3d4e5f60011",
            reference_today=ref_today,
        )
        self.assertEqual(clean["verdict"], "verified_authentic")
        self.assertGreaterEqual(clean["authenticity_score"], 90)

        tampered = verify_product_authenticity(
            barcode="8901491101830",  # bad check digit
            batch_number="BATCH-IN-2026-884",  # recalled batch
            mfg_date="2027-02-01",  # future mfg date
            expiry_date="2026-01-01",  # expired & inverted
            fssai_license="99999",  # invalid FSSAI
            qr_payload="CLONED-QR-001",
            seen_duplicate_serials=["CLONED-QR-001"],
            visual_fingerprint="0000000000000000",
            reference_visual_fingerprint="ffffffffffffffff",
            reference_today=ref_today,
        )
        self.assertEqual(tampered["verdict"], "suspicious_or_unsafe")
        signals = {a["signal"] for a in tampered["anomalies"]}
        self.assertTrue({"barcode_checksum", "recalled_batch", "future_mfg_date", "expired_product", "duplicate_qr_serial", "visual_packaging_mismatch", "fssai_license"} <= signals)

    def test_expiry_and_batch_tracker(self) -> None:
        ref = date(2026, 12, 19)
        expired = evaluate_batch_and_expiry("8901058851234", "Test Cereal", "B100", "2025-01-01", "2026-06-01", today=ref)
        self.assertEqual(expired["status"], "expired")

        recalled = evaluate_batch_and_expiry("8901058851234", "Test Cereal", "BATCH-IN-2026-884", "2026-08-01", "2027-08-01", today=ref)
        self.assertTrue(recalled["recalled"])
        self.assertEqual(recalled["status"], "recalled_do_not_use")

        fresh = evaluate_batch_and_expiry("8901058859990", "Oats", "OK-777", "2026-10-01", "2027-10-01", today=ref)
        self.assertEqual(fresh["status"], "fresh")

    def test_regulatory_compliance_india_and_eu(self) -> None:
        scrub = find_product_by_id("prod_scrub_microbead_10")
        cereal = find_product_by_id("prod_choco_cereal_01")
        oats = find_product_by_id("prod_oat_plain_03")
        assert scrub and cereal and oats

        scrub_in = check_regulatory_compliance(scrub, parse_and_normalize_ingredients(scrub.ingredients_raw), jurisdiction="IN")
        self.assertFalse(scrub_in["compliant"])
        self.assertIn("microbeads_rinse_off_ban", [v["rule"] for v in scrub_in["violations_and_advisories"]])

        cereal_eu = check_regulatory_compliance(cereal, parse_and_normalize_ingredients(cereal.ingredients_raw), jurisdiction="EU")
        self.assertFalse(cereal_eu["compliant"])

        oats_in = check_regulatory_compliance(oats, parse_and_normalize_ingredients(oats.ingredients_raw), jurisdiction="IN")
        self.assertTrue(oats_in["compliant"])

    def test_child_safety_infant_and_toddler(self) -> None:
        honey_item = ProductRecord("h1", "8901000000001", "Raw Forest Honey", "Wild", "food", "sweetener", "Raw Honey (100%)")
        infant = assess_child_safety(honey_item, parse_and_normalize_ingredients(honey_item.ingredients_raw), age_band="0-12m")
        self.assertFalse(infant["suitable"])
        self.assertIn("infant_botulism", [f["category"] for f in infant["flags"]])

        serum = find_product_by_id("prod_serum_retinol_07")
        assert serum
        toddler_cos = assess_child_safety(serum, parse_and_normalize_ingredients(serum.ingredients_raw), age_band="1-3y")
        self.assertFalse(toddler_cos["suitable"])
        self.assertIn("regulatory_pediatric_ban", [f["category"] for f in toddler_cos["flags"]])

    def test_product_safety_timeline(self) -> None:
        serum = find_product_by_id("prod_serum_retinol_07")
        assert serum
        tl = build_product_safety_timeline(serum, parse_and_normalize_ingredients(serum.ingredients_raw))
        self.assertGreaterEqual(tl["event_count"], 2)


if __name__ == "__main__":
    unittest.main()
