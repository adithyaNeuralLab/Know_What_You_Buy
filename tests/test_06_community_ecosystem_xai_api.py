"""Test Suite 06: Community Verification, Privacy, XAI, Leaderboard, Unified Intelligence Engine & Live HTTP API."""
from __future__ import annotations

import json
import sys
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.data.products_catalog import find_product_by_id
from app.models.schemas import UserProfile
from app.services.crowdsourcing_service import erase_user_data, record_privacy_consent, submit_missing_product
from app.services.intelligence.community_verification import get_revision_history, submit_community_correction
from app.services.intelligence.ecosystem_analytics import (
    build_offline_regional_sync_pack,
    compute_public_transparency_leaderboard,
    compute_research_analytics,
)
from app.services.intelligence.kwyb_intelligence_engine import run_kwyb_intelligence_engine
from app.services.intelligence.regional_intelligence import query_regional_products
from run_server import KwybHandler


class TestEcosystemXaiAndLiveApi(unittest.TestCase):
    def test_community_verification_and_privacy_erasure(self) -> None:
        rev_expert = submit_community_correction(
            "prod_choco_cereal_01",
            "expert_rd_01",
            "added_sugar_g",
            31.0,
            image_evidence_uri="s3://evidence/label1.jpg",
            ocr_match_confidence=0.95,
        )
        self.assertEqual(rev_expert["status"], "auto_approved_high_confidence")
        self.assertGreaterEqual(len(get_revision_history("prod_choco_cereal_01")), 1)

        rev_no_photo = submit_community_correction("prod_choco_cereal_01", "new_user_99", "brand", "FakeBrand")
        self.assertEqual(rev_no_photo["status"], "needs_image_evidence")

        sub = submit_missing_product({"barcode": "8909999999999", "product_name": "Millet Bar", "brand": "MilletsCo"})
        self.assertTrue(sub["accepted"])

        consent = record_privacy_consent("user_dpdp_01", True, True)
        self.assertTrue(consent["on_device_processing_preferred"])
        erased = erase_user_data("user_dpdp_01")
        self.assertTrue(erased["erased"])

    def test_unified_kwyb_intelligence_engine_and_xai(self) -> None:
        cereal = find_product_by_id("prod_choco_cereal_01")
        assert cereal
        report = run_kwyb_intelligence_engine(
            cereal,
            profile=UserProfile(display_name="Diabetic Shopper", medical_conditions=["diabetes"], language="hi"),
            batch_number="LOT-2026-OK",
            mfg_date="2026-09-01",
            expiry_date="2027-09-01",
            fssai_license="10012022000123",
            net_weight_g=400.0,
            ocr_confidence=0.88,
        )
        self.assertEqual(report["engine"], "KWYB Intelligence Engine v2.0")
        ci = report["explainable_ai"]["confidence_interval_95"]
        self.assertLessEqual(ci["low"], report["explainable_ai"]["point_score"])
        self.assertGreaterEqual(ci["high"], report["explainable_ai"]["point_score"])
        self.assertIsNotNone(report["nova_processing"])
        self.assertIsNotNone(report["nutrition_intelligence"])
        self.assertIsNotNone(report["highlighted_scientific_evidence"])

    def test_regional_offline_sync_leaderboard_and_research_analytics(self) -> None:
        reg = query_regional_products(state_code="KA", category="food")
        self.assertEqual(reg["region"], "Karnataka")
        self.assertGreaterEqual(reg["count"], 3)

        sync = build_offline_regional_sync_pack("IN")
        self.assertGreaterEqual(sync["product_count"], 10)

        lb = compute_public_transparency_leaderboard(jurisdiction="IN")
        self.assertGreaterEqual(lb["brands_ranked"], 5)
        self.assertEqual(lb["leaderboard"][0]["rank"], 1)

        analytics = compute_research_analytics()
        self.assertGreaterEqual(analytics["products_analyzed"], 10)

    def test_live_http_v1_and_v2_endpoints(self) -> None:
        server = ThreadingHTTPServer(("127.0.0.1", 0), KwybHandler)
        port = server.server_address[1]
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            def _get(path: str) -> dict:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=3) as r:
                    self.assertEqual(r.status, 200)
                    return json.loads(r.read().decode("utf-8"))

            def _post(path: str, payload: dict) -> dict:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}{path}",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=3) as r:
                    self.assertEqual(r.status, 200)
                    return json.loads(r.read().decode("utf-8"))

            self.assertEqual(_get("/health")["status"], "ok")
            self.assertGreaterEqual(_get("/api/v2/intelligence/leaderboard")["brands_ranked"], 5)
            self.assertGreaterEqual(_get("/api/v2/intelligence/evidence?q=aspartame")["paper_count"], 2)
            self.assertGreaterEqual(_get("/api/v2/intelligence/graph")["node_count"], 10)
            self.assertGreaterEqual(_get("/api/v2/intelligence/regional?state=KA")["count"], 3)

            scan = _post("/api/v1/scan/barcode", {"barcode": "8901058851234"})
            self.assertTrue(scan["lookup"]["found"])

            unified = _post("/api/v2/intelligence/analyze", {"product_id_or_barcode": "prod_choco_cereal_01"})
            self.assertEqual(unified["engine"], "KWYB Intelligence Engine v2.0")

            myth = _post("/api/v2/intelligence/misinformation/check", {"claim_text": "MSG causes brain damage"})
            self.assertTrue(myth["myth_detected"])

            vis = _post("/api/v2/intelligence/visual-search", {"packaging_text": "BareScience SolShield SPF 50"})
            self.assertGreaterEqual(vis["matches_found"], 1)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
