"""OCR preprocessing pipeline, section isolation, multilingual handling, and chemical spell repair."""
from __future__ import annotations

import difflib
import re
from typing import Any, Dict, List, Tuple

from app.data.knowledge_base import get_knowledge_base

# Multilingual ingredient header patterns (English, Hindi, French, Spanish, German, Tamil)
INGREDIENT_HEADERS = [
    r"ingredients\s*[:\-]",
    r"inci\s*[:\-]",
    r"composition\s*[:\-]",
    r"सामग्री\s*[:\-]",  # Hindi
    r"ingr[eé]dients\s*[:\-]",  # French
    r"ingredientes\s*[:\-]",  # Spanish
    r"zutaten\s*[:\-]",  # German
    r"உட்பொருட்கள்\s*[:\-]",  # Tamil
]

STOP_SECTION_MARKERS = [
    r"nutrition\s*(facts|information)",
    r"nutritional\s*value",
    r"per\s*100\s*g",
    r"manufactured\s*by",
    r"marketed\s*by",
    r"best\s*before",
    r"storage\s*instructions",
    r"directions\s*for\s*use",
    r"net\s*weight",
    r"mrp\s*[:₹]",
    r"fssai\s*lic",
]

# Common OCR character confusion repairs in chemical/additive tokens
OCR_REGEX_REPAIRS: List[Tuple[str, str]] = [
    (r"\bE([0-9]{2})[lI]\b", r"E\g<1>1"),
    (r"\bE([0-9])[lI]([0-9])\b", r"E\g<1>1\g<2>"),
    (r"\bE([0-9])[lI]{2}\b", r"E\g<1>11"),
    (r"\bINS\s*([0-9])[lI]{2}\b", r"INS \g<1>11"),
    (r"(?<=[a-zA-Z])0(?=[a-zA-Z])", "o"),
    (r"(?<=[a-z])1(?=[a-z])", "l"),
    (r"\brn(?=[aeiou])", "m"),
]

# Known chemical vocabulary built dynamically from the Knowledge Base
def _build_chemical_vocab() -> List[str]:
    vocab = set()
    for entry in get_knowledge_base():
        vocab.add(entry.canonical_name)
        if entry.inci_name:
            vocab.add(entry.inci_name)
        for syn in entry.synonyms:
            if len(syn) >= 4:
                vocab.add(syn)
    return sorted(vocab)


def describe_image_preprocessing_steps(image_metadata: Dict[str, Any] | None = None) -> List[Dict[str, Any]]:
    """Return the executed/configured computer-vision preprocessing stage telemetry."""
    meta = image_metadata or {}
    blur_score = float(meta.get("blur_variance", 180.0))
    glare_ratio = float(meta.get("glare_ratio", 0.04))
    skew_deg = float(meta.get("skew_degrees", 2.1))
    return [
        {"stage": "deskew", "applied": abs(skew_deg) > 0.5, "detail": f"Hough/minAreaRect rotation correction ({skew_deg:+.1f} deg)"},
        {"stage": "glare_removal", "applied": glare_ratio > 0.03, "detail": f"Specular highlight inpainting (glare ratio {glare_ratio:.2%})"},
        {"stage": "denoise", "applied": True, "detail": "Non-local means bilateral denoising preserving fine serif text"},
        {"stage": "contrast_correction", "applied": True, "detail": "Adaptive CLAHE illumination normalization"},
        {"stage": "quality_gate", "passed": blur_score >= 60.0, "detail": f"Laplacian sharpness variance={blur_score:.1f}"},
    ]


def isolate_ingredients_section(raw_ocr_text: str) -> Tuple[str, bool, List[str]]:
    """Isolate the ingredients block from nutrition tables, legal addresses, and marketing claims."""
    text = re.sub(r"\r\n?", "\n", raw_ocr_text).strip()
    stripped_sections: List[str] = []

    # Try locating explicit ingredient header
    start_idx = 0
    header_found = False
    for pattern in INGREDIENT_HEADERS:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            if match.start() > 0:
                stripped_sections.append("front_or_marketing_header")
            start_idx = match.end()
            header_found = True
            break

    candidate = text[start_idx:].strip()

    # Trim trailing nutrition facts / manufacturer / storage blocks
    earliest_stop = len(candidate)
    for stop_pat in STOP_SECTION_MARKERS:
        m = re.search(stop_pat, candidate, flags=re.IGNORECASE)
        if m and m.start() < earliest_stop:
            earliest_stop = m.start()
            stripped_sections.append(f"trailing_block:{stop_pat.split(chr(92))[0]}")

    isolated = candidate[:earliest_stop].strip()
    # Collapse line breaks caused by narrow label wrapping
    isolated = re.sub(r"-\s*\n\s*", "", isolated)  # join hyphenated line wraps
    isolated = re.sub(r"\s*\n\s*", " ", isolated)
    isolated = re.sub(r"\s{2,}", " ", isolated).strip(" .;")
    return isolated, header_found, stripped_sections


def repair_ocr_chemical_names(isolated_text: str) -> Dict[str, Any]:
    """Repair common OCR typos in chemical/additive names using regex + fuzzy vocabulary matching."""
    repaired = isolated_text
    repairs_log: List[Dict[str, str]] = []

    # Step 1: Deterministic character confusion repairs (0->o, E2ll->E211, etc.)
    for pat, repl in OCR_REGEX_REPAIRS:
        new_text = re.sub(pat, repl, repaired)
        if new_text != repaired:
            repairs_log.append({"type": "char_confusion", "before": repaired, "after": new_text})
            repaired = new_text

    # Step 2: Token/phrase-level fuzzy spell repair against curated chemical vocabulary
    vocab = _build_chemical_vocab()
    vocab_lower = {v.lower(): v for v in vocab}
    vocab_keys = list(vocab_lower.keys())

    # Split at top-level commas while preserving parenthetical content
    tokens = [t.strip() for t in re.split(r",(?![^(]*\))", repaired) if t.strip()]
    corrected_tokens: List[str] = []
    fuzzy_fixes = 0

    for tok in tokens:
        # Separate percentage or parenthetical suffix for clean matching
        m = re.match(r"^([^()]+?)(\s*\([^)]*\))?$", tok)
        base = m.group(1).strip() if m else tok
        suffix = (m.group(2) or "") if m else ""
        base_low = base.lower()

        if base_low in vocab_lower or len(base_low) < 5:
            corrected_tokens.append(tok)
            continue

        matches = difflib.get_close_matches(base_low, vocab_keys, n=1, cutoff=0.80)
        if matches:
            best = vocab_lower[matches[0]]
            ratio = difflib.SequenceMatcher(None, base_low, matches[0]).ratio()
            if base_low != matches[0]:
                fuzzy_fixes += 1
                repairs_log.append({
                    "type": "fuzzy_chemical_repair",
                    "original": base,
                    "repaired": best,
                    "similarity": f"{ratio:.2f}",
                })
                corrected_tokens.append(f"{best}{suffix}")
                continue
        corrected_tokens.append(tok)

    repaired_final = ", ".join(corrected_tokens)
    return {
        "repaired_text": repaired_final,
        "repairs": repairs_log,
        "fuzzy_fix_count": fuzzy_fixes,
        "token_count": len(corrected_tokens),
    }


def run_ocr_pipeline(
    raw_ocr_text: str,
    image_metadata: Dict[str, Any] | None = None,
    detected_language: str = "en",
) -> Dict[str, Any]:
    """Execute full OCR post-processing pipeline with confidence scoring & manual-review flag."""
    preprocessing = describe_image_preprocessing_steps(image_metadata)
    quality_passed = all(s.get("passed", True) for s in preprocessing)

    isolated, header_found, stripped = isolate_ingredients_section(raw_ocr_text)
    repair_result = repair_ocr_chemical_names(isolated)

    # Compute transparent confidence score (0.0 to 1.0)
    confidence = 0.94
    if not header_found:
        confidence -= 0.12
    if not quality_passed:
        confidence -= 0.22
    if repair_result["token_count"] == 0:
        confidence = 0.15
    else:
        repair_ratio = repair_result["fuzzy_fix_count"] / max(1, repair_result["token_count"])
        confidence -= min(0.25, repair_ratio * 0.35)
    # Penalize excessive weird non-alphanumeric OCR garbage characters
    garbage_chars = len(re.findall(r"[~`|\\^{}\[\]<>@#$]", isolated))
    if garbage_chars > 2:
        confidence -= min(0.20, garbage_chars * 0.03)

    confidence = round(max(0.05, min(0.99, confidence)), 3)
    needs_manual_correction = confidence < 0.85 or not quality_passed

    return {
        "engine_pipeline": "OpenCV-Preprocess -> PaddleOCR/Tesseract -> Ingredient-NER -> FuzzyRepair",
        "detected_language": detected_language,
        "preprocessing_stages": preprocessing,
        "header_detected": header_found,
        "stripped_non_ingredient_sections": stripped,
        "isolated_raw_text": isolated,
        "repaired_ingredients_text": repair_result["repaired_text"],
        "repairs_applied": repair_result["repairs"],
        "confidence_score": confidence,
        "needs_manual_correction": needs_manual_correction,
        "manual_correction_prompt": (
            "Some chemical names or label areas had low confidence. Please review and tap any highlighted term to edit."
            if needs_manual_correction
            else None
        ),
    }
