"""Test Suite 01: Barcode Validation, OCR Pipeline, and Ingredient Normalization."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.services.barcode_service import lookup_barcode, validate_gtin_checksum
from app.services.normalization_engine import parse_and_normalize_ingredients
from app.services.ocr_pipeline import run_ocr_pipeline


class TestBarcodeOcrNormalization(unittest.TestCase):
    def test_gtin_checksums_all_formats(self) -> None:
        self.assertEqual(validate_gtin_checksum("8901491101837"), (True, "EAN-13"))
        self.assertEqual(validate_gtin_checksum("012000161155"), (True, "UPC-A"))
        self.assertEqual(validate_gtin_checksum("96385074"), (True, "EAN-8"))
        ok, err = validate_gtin_checksum("8901491101830")
        self.assertFalse(ok)
        self.assertIn("Invalid", err)
        ok2, err2 = validate_gtin_checksum("12345")
        self.assertFalse(ok2)
        self.assertIn("Unsupported", err2)

    def test_barcode_lookup_cache_hit_and_miss(self) -> None:
        hit = lookup_barcode("8901058851234", allow_live_remote=False)
        self.assertTrue(hit["found"])
        self.assertTrue(hit["cache_hit"])
        self.assertLess(hit["latency_ms"], 3000.0)

        miss = lookup_barcode("8909999999991", allow_live_remote=False)
        self.assertFalse(miss["found"])
        self.assertEqual(miss["fallback_action"], "prompt_label_photo_ocr_and_crowdsource")

    def test_ocr_isolation_and_chemical_repair(self) -> None:
        raw = (
            "NEW PACK!\n"
            "Ingredients: Refined Wheat Flour (45%), Sugar, S0dium Benz0ate (E2ll), "
            "Malt0dextrin, Tartrazlne (E102).\n"
            "Nutrition Facts per 100g: Energy 420 kcal. Best before 6 months."
        )
        res = run_ocr_pipeline(raw, image_metadata={"blur_variance": 175.0, "glare_ratio": 0.04})
        self.assertTrue(res["header_detected"])
        self.assertNotIn("Nutrition Facts", res["isolated_raw_text"])
        self.assertIn("E211", res["repaired_ingredients_text"])
        self.assertIn("Sodium Benzoate", res["repaired_ingredients_text"])

    def test_ocr_multilingual_header_and_low_quality_gate(self) -> None:
        hindi_label = "सामग्री: Sugar, Palm Oil, Salt. MRP: ₹40"
        res_hi = run_ocr_pipeline(hindi_label, detected_language="hi")
        self.assertTrue(res_hi["header_detected"])
        self.assertNotIn("MRP", res_hi["isolated_raw_text"])

        blurry = run_ocr_pipeline("blury ~~~ ###", image_metadata={"blur_variance": 20.0})
        self.assertTrue(blurry["needs_manual_correction"])
        self.assertIsNotNone(blurry["manual_correction_prompt"])

    def test_nested_parsing_cas_enumbers_and_trace_separation(self) -> None:
        raw = (
            "Whole Grain Oats (60%), Chocolate Coating (Sugar, Cocoa Solids, E322), "
            "532-32-1, _Wheat_ flour*. May contain traces of peanuts, eggs, sesame."
        )
        parsed = parse_and_normalize_ingredients(raw)
        ids = [p.canonical_id for p in parsed]
        self.assertIn("ing_whole_oats", ids)
        self.assertIn("ing_sugar", ids)
        self.assertIn("ing_soy_lecithin", ids)
        self.assertIn("ing_sodium_benzoate", ids)
        self.assertIn("ing_wheat_flour", ids)
        # "May contain traces" must NOT pollute primary parsed ingredients
        self.assertNotIn("ing_peanuts", ids)
        self.assertNotIn("ing_eggs", ids)

    def test_chemical_suffix_guard_sulfates_not_sulfites(self) -> None:
        parsed = parse_and_normalize_ingredients("Water, Calcium, Magnesium, Sulfates, Chlorides")
        ids = [p.canonical_id for p in parsed]
        self.assertNotIn("ing_sulfites", ids)


if __name__ == "__main__":
    unittest.main()
