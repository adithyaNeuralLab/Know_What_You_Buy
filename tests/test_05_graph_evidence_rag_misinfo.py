"""Test Suite 05: Ingredient Graph, Evidence Explorer, Misinformation, RAG, Translator, Voice, Visual Search & Sustainability."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.data.knowledge_base import MEDICAL_DISCLAIMER
from app.data.products_catalog import find_product_by_id
from app.services.intelligence.evidence_explorer import explore_scientific_evidence
from app.services.intelligence.ingredient_graph import build_ingredient_graph
from app.services.intelligence.label_translator import translate_label_ingredients
from app.services.intelligence.misinformation_detector import check_claim_for_misinformation
from app.services.intelligence.substitution_engine import suggest_personalized_substitutions
from app.services.intelligence.supply_chain import analyze_supply_chain
from app.services.intelligence.sustainability_analyzer import analyze_sustainability_footprint
from app.services.intelligence.visual_search import visual_search_product
from app.services.intelligence.voice_assistant import answer_voice_shopping_query
from app.services.normalization_engine import parse_and_normalize_ingredients
from app.services.rag_assistant import answer_grounded_question
from app.models.schemas import UserProfile


class TestGraphEvidenceRagVoiceVisual(unittest.TestCase):
    def test_ingredient_relationship_graph(self) -> None:
        graph = build_ingredient_graph(focus_ingredient_ids=["ing_retinol", "ing_glycolic_acid", "ing_niacinamide"])
        self.assertGreater(graph["node_count"], 5)
        relations = {e["relation"] for e in graph["edges"]}
        self.assertIn("INTERACTS_WITH", relations)
        self.assertIn("SAFER_SUBSTITUTE", relations)
        self.assertIn("SUPPORTED_BY", relations)

    def test_scientific_evidence_explorer_and_misinformation_detector(self) -> None:
        ev = explore_scientific_evidence("aspartame")
        self.assertGreaterEqual(ev["paper_count"], 2)
        self.assertTrue(all("limitations" in p and "study_type" in p for p in ev["papers"]))

        myth = check_claim_for_misinformation("Does SLS causes cancer in shampoo?")
        self.assertTrue(myth["myth_detected"])
        self.assertEqual(myth["verdict"], "false_myth")

        myth2 = check_claim_for_misinformation("Titanium dioxide in sunscreen is banned in Europe")
        self.assertTrue(myth2["myth_detected"])
        self.assertEqual(myth2["verdict"], "misleading_context_error")

    def test_rag_grounding_and_ungrounded_refusal(self) -> None:
        serum = find_product_by_id("prod_serum_retinol_07")
        ans = answer_grounded_question("Is this safe during pregnancy?", product=serum)
        self.assertTrue(ans["grounded"])
        self.assertIn("Retinol", ans["answer"])
        self.assertEqual(ans["disclaimer"], MEDICAL_DISCLAIMER)

        refusal = answer_grounded_question("Does xyloquartzium-999 cure baldness?")
        self.assertFalse(refusal["grounded"])
        self.assertEqual(refusal["confidence"], "insufficient_evidence")

    def test_multilingual_label_translator_and_voice_assistant(self) -> None:
        cereal = find_product_by_id("prod_choco_cereal_01")
        assert cereal
        parsed = parse_and_normalize_ingredients(cereal.ingredients_raw)

        hi = translate_label_ingredients(parsed, target_language="hi")
        self.assertEqual(hi["target_language"], "hi")
        self.assertIn("चीनी", hi["voice_script"])

        ta = translate_label_ingredients(parsed, target_language="ta")
        self.assertIn("சர்க்கரை", ta["voice_script"])

        voice = answer_voice_shopping_query(
            "Is this cereal suitable for someone trying to reduce sugar intake?",
            product=cereal,
            language="en",
        )
        self.assertIn("NOT ideal", voice["spoken_response"])

    def test_visual_search_substitutions_supply_chain_and_sustainability(self) -> None:
        vis = visual_search_product(
            packaging_text="BareScience DermaCalm 5% Niacinamide Ceramide Serum",
            detected_logos=["barescience"],
            dominant_colors=["white", "teal"],
            category_hint="cosmetics",
        )
        self.assertGreaterEqual(vis["matches_found"], 1)
        self.assertEqual(vis["candidates"][0]["product_id"], "prod_serum_barrier_08")

        serum = find_product_by_id("prod_serum_retinol_07")
        cleaner_eco = find_product_by_id("prod_cleaner_plant_13")
        assert serum and cleaner_eco

        subs = suggest_personalized_substitutions(serum, parse_and_normalize_ingredients(serum.ingredients_raw), 25, UserProfile())
        self.assertGreaterEqual(len(subs["ingredient_level_substitutions"]), 2)

        sc = analyze_supply_chain(serum, parse_and_normalize_ingredients(serum.ingredients_raw))
        self.assertIn("traceability_score", sc)

        sust_eco = analyze_sustainability_footprint(cleaner_eco, parse_and_normalize_ingredients(cleaner_eco.ingredients_raw))
        self.assertEqual(sust_eco["eco_grade"], "A")


if __name__ == "__main__":
    unittest.main()
