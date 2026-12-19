"""Test Suite 07: Real Open-Source Data Accuracy & Regression Benchmark.

Runs Know What You Buy directly against the real open-source dataset fetched from:
- Open Food Facts (37 real packaged food products with ground-truth NOVA, Nutri-Score, allergens)
- Open Beauty Facts (15 real cosmetic/INCI products)
- Open Products Facts (7 real household products)
- OpenAlex Scholarly Graph (real peer-reviewed literature)

Enforces strict accuracy regression floors so future changes never degrade accuracy.
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmarks.evaluate_accuracy import DATASET_PATH, evaluate_dataset


class TestOpenSourceAccuracyBenchmark(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert DATASET_PATH.exists(), f"Missing open-source dataset snapshot at {DATASET_PATH}"
        cls.raw_dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
        cls.report = evaluate_dataset(DATASET_PATH)

    def test_dataset_integrity(self) -> None:
        self.assertGreaterEqual(self.raw_dataset["counts"]["total_products"], 50)
        self.assertGreaterEqual(self.raw_dataset["counts"]["food"], 30)
        self.assertGreaterEqual(self.raw_dataset["counts"]["cosmetics"], 10)
        self.assertGreaterEqual(len(self.raw_dataset.get("literature", {})), 5)

    def test_normalization_coverage_floor(self) -> None:
        cov = self.report["normalization"]["coverage_pct"]
        self.assertGreaterEqual(cov, 62.0, f"Normalization coverage regressed to {cov}%")

    def test_allergen_precision_and_f1_floor(self) -> None:
        alg = self.report["allergen_detection"]
        self.assertGreaterEqual(alg["precision_pct"], 95.0, f"Allergen precision regressed: {alg}")
        self.assertGreaterEqual(alg["f1_pct"], 85.0, f"Allergen F1 regressed: {alg}")

    def test_nova_classification_accuracy_floor(self) -> None:
        nova = self.report["nova_classification"]
        self.assertGreaterEqual(nova["exact_accuracy_pct"], 82.0, f"NOVA exact accuracy regressed: {nova}")
        self.assertGreaterEqual(nova["within_1_accuracy_pct"], 86.0, f"NOVA within-1 accuracy regressed: {nova}")

    def test_nutriscore_concordance_floor(self) -> None:
        ns = self.report["nutriscore_concordance"]
        self.assertGreaterEqual(ns["spearman_rho"], 0.80, f"Nutri-Score Spearman rho regressed: {ns}")
        self.assertGreaterEqual(ns["grade_within_1_pct"], 82.0, f"Nutri-Score within-1 grade regressed: {ns}")

    def test_ocr_recovery_and_latency_sla(self) -> None:
        self.assertGreaterEqual(self.report["ocr_recovery"]["canonical_recovery_pct"], 95.0)
        self.assertLess(self.report["performance"]["p95_latency_ms"], 500.0)


if __name__ == "__main__":
    unittest.main()
