"""Greenwashing & Misleading Front-of-Pack Claims Detector.

Cross-checks marketing claims like 'Natural', 'Sugar-Free', 'No Preservatives',
'Paraben-Free', 'Hypoallergenic', 'Reef-Safe', and 'Clean Beauty' against the
actual normalized ingredient list and nutrition panel.
"""
from __future__ import annotations

from typing import Any, Dict, List

from app.models.schemas import ParsedIngredient, ProductRecord


def verify_front_of_pack_claims(
    product: ProductRecord,
    parsed_ingredients: List[ParsedIngredient],
) -> Dict[str, Any]:
    """Audit each front-of-pack marketing claim against normalized ingredients & nutrition facts."""
    claims = product.front_of_pack_claims or []
    entries = [p.entry for p in parsed_ingredients if p.entry]
    canonical_ids = {e.canonical_id for e in entries}
    all_tags = {tag for e in entries for tag in e.risk_tags}
    raw_low = product.ingredients_raw.lower()

    results: List[Dict[str, Any]] = []
    misleading_count = 0

    for claim in claims:
        cl = claim.lower()
        verdict = "unverified"
        explanation = "Claim requires third-party certification verification beyond the ingredient list."
        evidence_ingredients: List[str] = []

        # 1. "No Preservatives"
        if "no preservative" in cl or "preservative-free" in cl or "preservative free" in cl:
            preservatives = [
                e.canonical_name
                for e in entries
                if "preservative" in e.function.lower() or "synthetic_preservative" in e.risk_tags
            ]
            if preservatives:
                verdict = "contradicted"
                evidence_ingredients = preservatives
                explanation = f"Contradicted: Product actually contains preservative(s): {', '.join(preservatives)}."
            else:
                verdict = "verified"
                explanation = "Supported: No chemical preservatives detected in the declared ingredient list."

        # 2. "Paraben-Free"
        elif "paraben-free" in cl or "paraben free" in cl or "no paraben" in cl:
            parabens = [e.canonical_name for e in entries if "paraben" in e.risk_tags]
            if parabens:
                verdict = "contradicted"
                evidence_ingredients = parabens
                explanation = f"Contradicted: Contains {', '.join(parabens)} despite 'Paraben-Free' front-of-pack claim."
            else:
                verdict = "verified"
                explanation = "Supported: No paraben preservatives found in the ingredient list."

        # 3. "Sugar-Free" / "No Added Sugar"
        elif "sugar-free" in cl or "sugar free" in cl or "no added sugar" in cl:
            sugars = [e.canonical_name for e in entries if "free_sugar" in e.risk_tags]
            high_gi_fillers = [e.canonical_name for e in entries if e.canonical_id == "ing_maltodextrin"]
            total_sugar = product.nutrition.total_sugar_g if product.nutrition else 0.0
            if sugars or (product.nutrition and product.nutrition.added_sugar_g > 0.5):
                verdict = "contradicted"
                evidence_ingredients = sugars
                explanation = f"Contradicted: Contains free/added sugars ({', '.join(sugars) or f'{total_sugar}g/100g'})."
            elif high_gi_fillers:
                verdict = "misleading"
                evidence_ingredients = high_gi_fillers
                explanation = (
                    "Technically meets legal sugar-free labeling, BUT contains Maltodextrin "
                    "(Glycemic Index 85–105), which spikes blood glucose rapidly."
                )
            else:
                verdict = "verified"
                explanation = "Supported: No added sugars or high-glycemic maltodextrin detected."

        # 4. "Natural" / "Clean Beauty" / "Botanical" / "Eco-Fresh"
        elif any(k in cl for k in ("natural", "clean", "botanical", "eco", "pure", "wholesome")):
            synthetics = [
                e.canonical_name
                for e in entries
                if any(
                    t in e.risk_tags
                    for t in (
                        "synthetic_dye",
                        "synthetic_preservative",
                        "paraben",
                        "microplastic",
                        "endocrine_disruptor",
                        "trans_fat",
                        "corrosive",
                    )
                )
            ]
            if "artificial" in raw_low:
                synthetics.append("Artificial Flavour/Colorant")
            if synthetics:
                verdict = "misleading"
                evidence_ingredients = sorted(set(synthetics))
                explanation = (
                    f"Greenwashing Alert: Uses '{claim}' marketing while containing synthetic/flagged "
                    f"ingredients ({', '.join(evidence_ingredients)})."
                )
            else:
                verdict = "verified"
                explanation = "No synthetic dyes, harsh preservatives, or flagged petrochemicals found contradicting this claim."

        # 5. "Hypoallergenic" / "Gentle" / "Fragrance-Free"
        elif any(k in cl for k in ("hypoallergenic", "gentle", "fragrance-free", "fragrance free")):
            irritants = [
                e.canonical_name
                for e in entries
                if any(
                    t in e.risk_tags
                    for t in ("allergen_fragrance", "skin_irritant", "strong_skin_sensitizer")
                )
            ]
            if irritants:
                verdict = "contradicted" if "fragrance-free" in cl else "misleading"
                evidence_ingredients = irritants
                explanation = (
                    f"Contains known contact allergens or barrier irritants ({', '.join(irritants)}), "
                    "undermining the 'gentle/hypoallergenic' claim."
                )
            else:
                verdict = "verified"
                explanation = "Supported: Free of undisclosed fragrance, SLS, and high-sensitization preservatives."

        # 6. "Reef-Safe"
        elif "reef-safe" in cl or "reef safe" in cl:
            if "ing_oxybenzone" in canonical_ids:
                verdict = "contradicted"
                evidence_ingredients = ["Oxybenzone (Benzophenone-3)"]
                explanation = "Contradicted: Contains Oxybenzone, which is linked to coral bleaching and banned in Hawaii."
            else:
                verdict = "verified"
                explanation = "Supported: Does not contain Oxybenzone or flagged reef-toxic UV filters."

        # 7. "Zero Cholesterol" / "Sulfate-Free" / "Microplastic-Free" / "Plant-Based" / "Whole Grain" / "High Fiber"
        elif "sulfate-free" in cl:
            if "ing_sls" in canonical_ids:
                verdict = "contradicted"
                evidence_ingredients = ["Sodium Lauryl Sulfate (SLS)"]
                explanation = "Contradicted: Contains SLS."
            else:
                verdict = "verified"
                explanation = "Supported: No sulfates detected."
        elif "microplastic-free" in cl:
            if "microplastic" in all_tags:
                verdict = "contradicted"
                evidence_ingredients = ["Polyethylene Microbeads"]
                explanation = "Contradicted: Contains polyethylene microbeads."
            else:
                verdict = "verified"
                explanation = "Supported: No synthetic microbeads detected."
        elif "zero cholesterol" in cl:
            if "trans_fat" in all_tags or (product.nutrition and product.nutrition.trans_fat_g > 0.2):
                verdict = "misleading"
                evidence_ingredients = ["Partially Hydrogenated Vegetable Oil / Trans Fat"]
                explanation = (
                    "Health-Halo Marketing: Plant oils naturally have zero cholesterol, yet this product "
                    "contains industrial trans fats / high saturated fats that raise LDL ('bad') cholesterol."
                )
            else:
                verdict = "verified"
                explanation = "No dietary cholesterol ingredients found."
        elif "high fiber" in cl or "whole grain" in cl:
            if product.nutrition and product.nutrition.fiber_g >= 6.0:
                verdict = "verified"
                explanation = f"Supported: Contains {product.nutrition.fiber_g:.1f}g fiber per 100g."
            else:
                verdict = "misleading"
                explanation = "Fiber density does not meet the >=6g/100g high-fiber benchmark."
        elif "safe around home" in cl:
            if "corrosive" in all_tags or "lethal_mixing_hazard" in all_tags:
                verdict = "misleading"
                evidence_ingredients = [e.canonical_name for e in entries if "corrosive" in e.risk_tags]
                explanation = "Misleading: Contains corrosive chlorine bleach requiring ventilation and strict child-proof storage."
            else:
                verdict = "verified"
                explanation = "No corrosive or acute respiratory fume hazards detected."

        if verdict in ("contradicted", "misleading"):
            misleading_count += 1

        results.append(
            {
                "claim": claim,
                "verdict": verdict,  # verified, misleading, contradicted, unverified
                "explanation": explanation,
                "evidence_ingredients": evidence_ingredients,
            }
        )

    return {
        "claims_checked": len(results),
        "misleading_or_contradicted_count": misleading_count,
        "greenwashing_risk": (
            "high" if misleading_count >= 2 else ("moderate" if misleading_count == 1 else "low")
        ),
        "claim_verdicts": results,
    }
