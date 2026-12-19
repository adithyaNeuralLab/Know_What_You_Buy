"""Multilingual Voice-Based Shopping Assistant.

Answers natural shopping questions (e.g., 'Is this biscuit suitable for someone
trying to reduce sugar intake?') in English and regional Indian languages with
evidence-grounded spoken responses and citations.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from app.models.schemas import ProductRecord, UserProfile
from app.services.analysis_orchestrator import analyze_product_complete
from app.services.rag_assistant import answer_grounded_question

GREETINGS_BY_LANG = {
    "en": "Here is the evidence-based verdict:",
    "hi": "प्रमाण-आधारित निष्कर्ष यह है:",
    "ta": "ஆதார அடிப்படையிலான முடிவு:",
    "kn": "ಪುರಾವೆ ಆಧಾರಿತ ವಿವರಣೆ:",
    "bn": "প্রমাণ-ভিত্তিক ফলাফল:",
}


def answer_voice_shopping_query(
    utterance: str,
    product: Optional[ProductRecord] = None,
    profile: Optional[UserProfile] = None,
    language: str = "en",
) -> Dict[str, Any]:
    """Process a spoken shopping question and return concise voice-friendly + cited answer."""
    lang = language.lower().strip()
    active_profile = profile or UserProfile(language=lang)
    ul = utterance.lower()

    rag = answer_grounded_question(utterance, product=product, profile=active_profile)
    prefix = GREETINGS_BY_LANG.get(lang, GREETINGS_BY_LANG["en"])

    spoken_parts = [prefix]
    if product:
        analysis = analyze_product_complete(product, active_profile)
        score = analysis["score"]
        nutr = product.nutrition

        if any(k in ul for k in ("sugar", "sweet", "diabet", "glucose", "चीनी", "शुगर")):
            if nutr and nutr.total_sugar_g >= 15.0:
                spoken_parts.append(
                    f"{product.name} is NOT ideal if you are reducing sugar: it contains {nutr.total_sugar_g}g sugar per 100g "
                    f"(added sugar {nutr.added_sugar_g}g) and scored {score['score']} out of 100."
                )
            elif nutr:
                spoken_parts.append(
                    f"{product.name} is relatively low in sugar ({nutr.total_sugar_g}g per 100g), scoring {score['score']} out of 100."
                )
            alts = analysis["alternatives"]["alternatives"]
            if alts:
                spoken_parts.append(f"A better compatible swap is {alts[0]['name']} scoring {alts[0]['score']} out of 100.")
        elif any(k in ul for k in ("salt", "sodium", "bp", "blood pressure", "hypertension")):
            if nutr and nutr.sodium_mg >= 400:
                spoken_parts.append(
                    f"{product.name} is high in sodium at {nutr.sodium_mg:.0f}mg per 100g, which is significant for blood pressure management."
                )
            else:
                spoken_parts.append(f"{product.name} has modest sodium content.")
        else:
            spoken_parts.append(
                f"{product.name} scores {score['score']} out of 100 (Grade {score['letter_grade']}). "
                f"{analysis['personalization']['summary']}"
            )
    else:
        spoken_parts.append(rag["answer"].replace("**", "").replace("*", ""))

    return {
        "utterance": utterance,
        "language": lang,
        "spoken_response": " ".join(spoken_parts),
        "detailed_grounded_answer": rag["answer"],
        "citations": rag["citations"],
        "grounded": rag["grounded"],
        "disclaimer": rag["disclaimer"],
    }
