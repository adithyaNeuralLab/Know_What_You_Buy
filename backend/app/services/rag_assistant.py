"""Grounded Retrieval-Augmented Generation (RAG) Assistant.

Strictly retrieves from the expert-reviewed Knowledge Base and active product
records so answers are evidence-grounded, cited, non-alarmist, explicitly state
uncertainty, and carry mandatory medical disclaimers (zero ungrounded hallucination).
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from app.data.knowledge_base import KB_VERSION, MEDICAL_DISCLAIMER, get_knowledge_base
from app.models.schemas import IngredientEntry, ProductRecord, UserProfile
from app.services.normalization_engine import parse_and_normalize_ingredients


STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "cure", "do", "does",
    "for", "from", "has", "have", "how", "in", "is", "it", "me", "my", "not", "of",
    "on", "or", "should", "that", "the", "this", "to", "what", "when", "why", "with",
}


def _tokenize(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]{2,}", text.lower()) if t not in STOPWORDS}


def retrieve_relevant_entries(
    question: str,
    product: Optional[ProductRecord] = None,
    top_k: int = 4,
) -> List[IngredientEntry]:
    """BM25-inspired lexical + product-context retriever over the verified KB."""
    q_tokens = _tokenize(question)
    product_ids = set()
    if product:
        for p in parse_and_normalize_ingredients(product.ingredients_raw):
            if p.entry:
                product_ids.add(p.entry.canonical_id)

    scored: List[tuple[float, IngredientEntry]] = []
    for entry in get_knowledge_base():
        doc_text = " ".join(
            [
                entry.canonical_name,
                entry.function,
                entry.plain_language_summary,
                entry.why_it_matters,
                entry.hazard_vs_exposure_note,
                entry.e_number or "",
                entry.inci_name or "",
                " ".join(entry.synonyms),
                " ".join(entry.risk_tags),
                " ".join(entry.condition_flags.keys()),
                " ".join(entry.condition_flags.values()),
            ]
        )
        doc_tokens = _tokenize(doc_text)
        overlap = len(q_tokens & doc_tokens)
        score = float(overlap)

        # Boost exact ingredient mentions or ingredients present in the scanned product
        if entry.canonical_id in product_ids:
            score += 2.5
        if entry.e_number and entry.e_number.lower() in question.lower():
            score += 6.0
        for syn in entry.synonyms:
            if len(syn) >= 4 and syn.lower() in question.lower():
                score += 5.0
                break

        # Condition-focused boost (e.g., "pregnancy", "diabetes", "children", "eczema", "cancer")
        for cond in ("pregnancy", "pregnant", "diabetes", "diabetic", "hypertension", "blood pressure", "child", "kids", "eczema", "asthma"):
            if cond in question.lower():
                mapped = (
                    "pregnancy" if "pregnan" in cond else
                    "diabetes" if "diabet" in cond else
                    "hypertension" if "pressure" in cond or "hypertens" in cond else
                    "children" if cond in ("child", "kids") else cond
                )
                if mapped in entry.condition_flags and (not product_ids or entry.canonical_id in product_ids):
                    score += 4.0

        if score > 0:
            scored.append((score, entry))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [entry for _, entry in scored[:top_k]]


def answer_grounded_question(
    question: str,
    product: Optional[ProductRecord] = None,
    profile: Optional[UserProfile] = None,
) -> Dict[str, Any]:
    """Generate a strictly grounded, citation-backed answer from retrieved KB evidence."""
    retrieved = retrieve_relevant_entries(question, product=product, top_k=4)
    q_low = question.lower()

    if not retrieved:
        return {
            "question": question,
            "grounded": False,
            "confidence": "insufficient_evidence",
            "answer": (
                "I could not find verified monograph entries in our curated Knowledge Base matching "
                "your question. Rather than guessing, I recommend checking the exact ingredient spelling "
                "or consulting a qualified dermatologist, dietitian, or physician."
            ),
            "evidence_levels_used": [],
            "citations": [],
            "kb_version": KB_VERSION,
            "disclaimer": MEDICAL_DISCLAIMER,
        }

    # Build structured, non-alarmist grounded response
    lines: List[str] = []
    citations_map: Dict[str, Dict[str, Any]] = {}
    evidence_levels = set()

    asking_pregnancy = any(w in q_low for w in ("pregnan", "breastfeed", "lactat"))
    asking_diabetes = any(w in q_low for w in ("diabet", "blood sugar", "glycemic", "glucose"))
    asking_children = any(w in q_low for w in ("child", "kid", "baby", "infant", "toddler"))

    if product:
        lines.append(f"Based on our verified Knowledge Base (v{KB_VERSION}) for **{product.name}**:")
    else:
        lines.append(f"Based on our verified Knowledge Base (v{KB_VERSION}):")

    for entry in retrieved:
        evidence_levels.add(entry.evidence_level)
        for c in entry.citations:
            citations_map[f"{c.authority}:{c.title}"] = c.to_dict()

        if asking_pregnancy and "pregnancy" in entry.condition_flags:
            lines.append(
                f"- **{entry.canonical_name}** (Evidence: {entry.evidence_level.upper()}): "
                f"{entry.condition_flags['pregnancy']} Context: {entry.hazard_vs_exposure_note}"
            )
        elif asking_diabetes and "diabetes" in entry.condition_flags:
            lines.append(
                f"- **{entry.canonical_name}** (Evidence: {entry.evidence_level.upper()}): "
                f"{entry.condition_flags['diabetes']} Dose context: {entry.dose_context}"
            )
        elif asking_children and "children" in entry.condition_flags:
            lines.append(
                f"- **{entry.canonical_name}** (Evidence: {entry.evidence_level.upper()}): "
                f"{entry.condition_flags['children']} Dose context: {entry.dose_context}"
            )
        else:
            lines.append(
                f"- **{entry.canonical_name}** ({entry.function}; Evidence: {entry.evidence_level.upper()}): "
                f"{entry.why_it_matters} *Hazard vs. Exposure:* {entry.hazard_vs_exposure_note}"
            )

    if asking_pregnancy and product and not any("pregnancy" in e.condition_flags for e in retrieved):
        lines.append(
            "- No specific pregnancy-contraindicated ingredients (such as Retinol, high caffeine, or Butylparaben) "
            "were detected among the matched ingredients of this product, though you should always confirm the "
            "complete physical label with your OB/GYN."
        )

    return {
        "question": question,
        "product_context": product.name if product else None,
        "grounded": True,
        "retrieval_count": len(retrieved),
        "retrieved_ingredients": [e.canonical_name for e in retrieved],
        "evidence_levels_used": sorted(evidence_levels),
        "answer": "\n".join(lines),
        "citations": list(citations_map.values()),
        "kb_version": KB_VERSION,
        "uncertainty_note": "Evidence strength reflects consensus across cited agencies (FDA, EFSA, WHO/JECFA, FSSAI, EU CosIng). Where evidence is 'moderate' or 'limited', uncertainty is explicitly noted.",
        "disclaimer": MEDICAL_DISCLAIMER,
    }
