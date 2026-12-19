"""Misinformation Detection Module.

Identifies viral social-media myths about food, cosmetic, and household
ingredients and checks them against authoritative scientific consensus.
"""
from __future__ import annotations

from typing import Any, Dict, List

VIRAL_MYTH_DATABASE: List[Dict[str, Any]] = [
    {
        "myth_id": "myth_sls_cancer",
        "triggers": ["sls causes cancer", "sodium lauryl sulfate cancer", "shampoo causes cancer"],
        "claim_summary": "Sodium Lauryl Sulfate (SLS) in shampoos/toothpastes causes cancer.",
        "verdict": "false_myth",
        "scientific_reality": (
            "There is NO scientific or clinical evidence linking SLS to cancer. Neither IARC, NTP, "
            "FDA, nor EU SCCS classify SLS as a carcinogen. Its real documented issue is skin/eye "
            "irritation and barrier stripping in sensitive or eczema-prone skin."
        ),
        "evidence_level": "strong",
        "authorities": ["CIR", "ACS", "EU CosIng", "FDA"],
    },
    {
        "myth_id": "myth_msg_brain",
        "triggers": ["msg causes brain damage", "msg toxic", "chinese restaurant syndrome", "ajinomoto kills brain"],
        "claim_summary": "MSG (Monosodium Glutamate / Ajinomoto) causes brain damage or severe toxicity.",
        "verdict": "false_myth",
        "scientific_reality": (
            "Double-blind placebo-controlled trials reviewed by FDA, EFSA, and WHO/JECFA have NOT "
            "confirmed brain damage or systemic toxicity from dietary MSG at normal food doses "
            "(EFSA ADI: 30 mg/kg bw/day). Glutamate does not readily cross the blood-brain barrier "
            "from ordinary meals."
        ),
        "evidence_level": "strong",
        "authorities": ["FDA", "EFSA", "WHO/JECFA"],
    },
    {
        "myth_id": "myth_parabens_proven_cancer",
        "triggers": ["parabens proven to cause breast cancer", "parabens cause breast cancer", "all parabens are toxic"],
        "claim_summary": "All parabens are proven to cause breast cancer in humans.",
        "verdict": "misleading_overstated",
        "scientific_reality": (
            "No causal link between cosmetic paraben use and human breast cancer has been established. "
            "Nuance matters: short-chain Methylparaben and Ethylparaben are confirmed safe by EU SCCS "
            "up to 0.4%, whereas longer-chain Butylparaben and Propylparaben face tighter EU restrictions "
            "(<=0.14%) due to weak endocrine-disrupting potential in animal models."
        ),
        "evidence_level": "moderate",
        "authorities": ["EU SCCS", "FDA", "American Cancer Society"],
    },
    {
        "myth_id": "myth_aspartame_instant_cancer",
        "triggers": ["aspartame will definitely give you cancer", "diet soda guaranteed cancer", "aspartame banned"],
        "claim_summary": "Aspartame is banned or causes cancer at any single serving.",
        "verdict": "misleading_overstated",
        "scientific_reality": (
            "IARC classified Aspartame as Group 2B ('possibly carcinogenic' based on limited evidence — "
            "hazard identification), while WHO/JECFA simultaneously reaffirmed that typical intake "
            "below 40 mg/kg bw/day (~9–14 cans/day for an adult) is safe. People with PKU must strictly avoid it."
        ),
        "evidence_level": "moderate",
        "authorities": ["WHO/JECFA", "IARC", "EFSA", "FDA"],
    },
    {
        "myth_id": "myth_natural_always_safe",
        "triggers": ["chemical free", "chemical-free", "natural means 100% safe", "everything natural is safe"],
        "claim_summary": "Natural / 'chemical-free' products are automatically safe and non-allergenic.",
        "verdict": "false_myth",
        "scientific_reality": (
            "Everything physical (including water and oxygen) is made of chemicals. Many natural botanical "
            "extracts and essential oils (e.g., linalool, limonene, poison ivy, raw honey for infants <12m) "
            "are potent allergens or hazards. Safety depends on the molecule, dose, and exposure route—not natural vs. synthetic origin."
        ),
        "evidence_level": "strong",
        "authorities": ["WHO", "EU CosIng", "AAP"],
    },
    {
        "myth_id": "myth_titanium_sunscreen_banned",
        "triggers": ["titanium dioxide in sunscreen is banned", "mineral sunscreen banned in europe"],
        "claim_summary": "Titanium Dioxide is banned in sunscreens because Europe banned E171.",
        "verdict": "misleading_context_error",
        "scientific_reality": (
            "The 2022 EU ban applies ONLY to ingested food-grade Titanium Dioxide (E171). Topical cream/lotion "
            "sunscreens with Titanium Dioxide (CI 77891) remain approved up to 25% in the EU, US, and India "
            "because particles do not penetrate healthy skin (avoid inhaling loose sprays/powders)."
        ),
        "evidence_level": "strong",
        "authorities": ["EFSA", "EU CosIng", "FDA"],
    },
]


def check_claim_for_misinformation(claim_text: str) -> Dict[str, Any]:
    """Check a viral social-media statement against our authoritative myth/fact knowledge base."""
    cl = claim_text.lower().strip()
    matches: List[Dict[str, Any]] = []

    for entry in VIRAL_MYTH_DATABASE:
        if any(trig in cl for trig in entry["triggers"]):
            matches.append(entry)
        else:
            # Token overlap fallback
            trig_words = {w for t in entry["triggers"] for w in t.split() if len(w) >= 4}
            claim_words = {w for w in cl.replace("-", " ").split() if len(w) >= 4}
            if len(trig_words & claim_words) >= 2:
                matches.append(entry)

    if not matches:
        return {
            "claim_checked": claim_text,
            "myth_detected": False,
            "verdict": "unmatched_requires_manual_review",
            "message": "No matching viral myth pattern found. Check the Scientific Evidence Explorer or ask the Grounded RAG Assistant.",
            "matches": [],
        }

    top = matches[0]
    return {
        "claim_checked": claim_text,
        "myth_detected": True,
        "verdict": top["verdict"],
        "scientific_reality": top["scientific_reality"],
        "evidence_level": top["evidence_level"],
        "authorities": top["authorities"],
        "matches": matches,
    }
