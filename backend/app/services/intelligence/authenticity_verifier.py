"""AI-Powered Product Authenticity & Label Verification System.

Detects counterfeit, tampered, expired, and duplicate products using:
- GS1 barcode check digit & country prefix consistency (e.g., 890 = India)
- FSSAI 14-digit license structure & state-code validation
- Manufacturing / Expiry date chronology & shelf-life anomaly detection
- Batch number format & official recalled-batch cross-check
- Cryptographic/structured QR code verification
- Visual packaging fingerprint similarity (perceptual hash / color-layout distance)
"""
from __future__ import annotations

import hashlib
import re
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from app.services.barcode_service import validate_gtin_checksum

GS1_PREFIX_COUNTRIES = {
    "890": "India",
    "00": "USA/Canada",
    "01": "USA/Canada",
    "30": "France",
    "33": "France",
    "40": "Germany",
    "50": "United Kingdom",
    "80": "Italy",
    "84": "Spain",
    "880": "South Korea",
    "45": "Japan",
    "49": "Japan",
    "690": "China",
}

RECALLED_BATCHES = {
    "BATCH-IN-2026-884": {
        "agency": "FSSAI",
        "reason": "Undeclared peanut & sesame allergen detected during surveillance testing.",
        "severity": "critical",
    },
    "LOT-US-2026-412": {
        "agency": "FDA",
        "reason": "Elevated industrial trans fat above declared 0g nutrition label.",
        "severity": "high",
    },
    "CPSC-CLN-901": {
        "agency": "CPSC",
        "reason": "Faulty child-resistant spray cap on sodium hypochlorite bottle.",
        "severity": "critical",
    },
}


def _detect_gs1_country(barcode: str) -> str:
    digits = "".join(ch for ch in barcode if ch.isdigit())
    for prefix_len in (3, 2):
        pref = digits[:prefix_len]
        if pref in GS1_PREFIX_COUNTRIES:
            return GS1_PREFIX_COUNTRIES[pref]
    return "International/Other"


def _validate_fssai_license(fssai_number: Optional[str]) -> Dict[str, Any]:
    if not fssai_number:
        return {"provided": False, "valid": None, "note": "No FSSAI license number supplied."}
    digits = re.sub(r"\D", "", fssai_number)
    if len(digits) != 14:
        return {"provided": True, "valid": False, "note": f"Invalid length ({len(digits)} digits); genuine FSSAI licenses have exactly 14 digits."}
    if digits[0] not in ("1", "2"):
        return {"provided": True, "valid": False, "note": "First digit must be 1 (Licensed) or 2 (Registered)."}
    state_code = int(digits[1:3])
    if not (0 <= state_code <= 37):
        return {"provided": True, "valid": False, "note": f"Unrecognized FSSAI state/central code '{digits[1:3]}'."}
    return {
        "provided": True,
        "valid": True,
        "license_type": "Central License" if (digits[0] == "1" and state_code == 0) else ("State License" if digits[0] == "1" else "Registration"),
        "state_code": digits[1:3],
        "year_code": digits[3:5],
        "note": "Valid 14-digit FSSAI license structure.",
    }


def _parse_iso_date(val: Optional[str]) -> Optional[date]:
    if not val:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%Y"):
        try:
            dt = datetime.strptime(val.strip(), fmt)
            return dt.date()
        except ValueError:
            continue
    return None


def _hamming_similarity(fp_a: Optional[str], fp_b: Optional[str]) -> Optional[float]:
    if not fp_a or not fp_b:
        return None
    a = fp_a.strip().lower()
    b = fp_b.strip().lower()
    max_len = max(len(a), len(b))
    if max_len == 0:
        return 1.0
    # Pad shorter fingerprint
    a = a.ljust(max_len, "0")
    b = b.ljust(max_len, "0")
    matches = sum(1 for x, y in zip(a, b) if x == y)
    return round(matches / max_len, 3)


def verify_product_authenticity(
    barcode: str,
    batch_number: Optional[str] = None,
    mfg_date: Optional[str] = None,
    expiry_date: Optional[str] = None,
    fssai_license: Optional[str] = None,
    claimed_country_of_origin: Optional[str] = None,
    qr_payload: Optional[str] = None,
    visual_fingerprint: Optional[str] = None,
    reference_visual_fingerprint: Optional[str] = None,
    seen_duplicate_serials: Optional[List[str]] = None,
    reference_today: Optional[date] = None,
) -> Dict[str, Any]:
    """Run multi-signal authenticity, tamper, expiry, and counterfeit risk verification."""
    today = reference_today or date.today()
    anomalies: List[Dict[str, str]] = []
    trust_score = 100

    # 1. Barcode GS1 & checksum verification
    bc_valid, bc_fmt = validate_gtin_checksum(barcode)
    gs1_country = _detect_gs1_country(barcode)
    if not bc_valid:
        trust_score -= 35
        anomalies.append({
            "signal": "barcode_checksum",
            "severity": "critical",
            "detail": f"Barcode failed GS1 check-digit validation: {bc_fmt}",
        })

    if claimed_country_of_origin and gs1_country != "International/Other":
        if claimed_country_of_origin.lower() not in gs1_country.lower() and gs1_country.lower() not in claimed_country_of_origin.lower():
            trust_score -= 10
            anomalies.append({
                "signal": "origin_prefix_mismatch",
                "severity": "low",
                "detail": f"GS1 barcode prefix maps to {gs1_country}, while label claims '{claimed_country_of_origin}' (note: brand HQ vs manufacturing plant can legitimately differ).",
            })

    # 2. FSSAI license structure check
    fssai_check = _validate_fssai_license(fssai_license)
    if fssai_check["provided"] and not fssai_check["valid"]:
        trust_score -= 25
        anomalies.append({
            "signal": "fssai_license",
            "severity": "high",
            "detail": fssai_check["note"],
        })

    # 3. Manufacturing & Expiry Date Verification
    mfg = _parse_iso_date(mfg_date)
    exp = _parse_iso_date(expiry_date)
    expiry_status = "unknown"
    days_remaining = None
    if mfg and mfg > today:
        trust_score -= 30
        anomalies.append({
            "signal": "future_mfg_date",
            "severity": "critical",
            "detail": f"Manufacturing date ({mfg.isoformat()}) is in the future — potential tampering/re-stamping.",
        })
    if exp:
        days_remaining = (exp - today).days
        if days_remaining < 0:
            expiry_status = "expired"
            trust_score -= 40
            anomalies.append({
                "signal": "expired_product",
                "severity": "critical",
                "detail": f"Product expired {abs(days_remaining)} day(s) ago on {exp.isoformat()}.",
            })
        elif days_remaining <= 30:
            expiry_status = "expiring_soon"
            anomalies.append({
                "signal": "expiring_soon",
                "severity": "moderate",
                "detail": f"Expires in {days_remaining} day(s) ({exp.isoformat()}).",
            })
        else:
            expiry_status = "valid"
    if mfg and exp and exp <= mfg:
        trust_score -= 35
        anomalies.append({
            "signal": "inverted_dates",
            "severity": "critical",
            "detail": "Expiry date is on or before manufacturing date — label tampering suspected.",
        })

    # 4. Batch recall & duplicate serial check
    recalled_info = None
    if batch_number:
        bn = batch_number.strip().upper()
        if bn in RECALLED_BATCHES:
            recalled_info = RECALLED_BATCHES[bn]
            trust_score -= 45
            anomalies.append({
                "signal": "recalled_batch",
                "severity": "critical",
                "detail": f"Batch {bn} matches active {recalled_info['agency']} recall: {recalled_info['reason']}",
            })
        elif len(bn) < 4:
            trust_score -= 10
            anomalies.append({
                "signal": "malformed_batch",
                "severity": "moderate",
                "detail": "Batch code is unusually short or missing standard lot characters.",
            })

    # 5. QR verification & duplicate anti-counterfeit serial detection
    qr_status = "not_provided"
    if qr_payload:
        qr_hash = hashlib.sha256(qr_payload.encode("utf-8")).hexdigest()[:12]
        if seen_duplicate_serials and qr_payload in seen_duplicate_serials:
            qr_status = "duplicate_cloned_qr"
            trust_score -= 35
            anomalies.append({
                "signal": "duplicate_qr_serial",
                "severity": "critical",
                "detail": f"QR serial token ({qr_hash}) was previously scanned in another location — possible cloned counterfeit packaging.",
            })
        elif barcode and barcode in qr_payload or qr_payload.startswith(("https://", "GS1:", "01")):
            qr_status = "valid_structure"
        else:
            qr_status = "unrecognized_format"
            trust_score -= 10

    # 6. Visual Packaging Comparison (perceptual hash similarity)
    visual_sim = _hamming_similarity(visual_fingerprint, reference_visual_fingerprint)
    if visual_sim is not None and visual_sim < 0.72:
        trust_score -= 25
        anomalies.append({
            "signal": "visual_packaging_mismatch",
            "severity": "high",
            "detail": f"Packaging visual fingerprint similarity is low ({visual_sim:.1%}); check typography, seal integrity, and hologram.",
        })

    trust_score = max(0, min(100, trust_score))
    verdict = (
        "verified_authentic"
        if trust_score >= 85 and not any(a["severity"] == "critical" for a in anomalies)
        else ("suspicious_or_unsafe" if trust_score < 60 or any(a["severity"] == "critical" for a in anomalies) else "review_advised")
    )

    return {
        "authenticity_score": trust_score,
        "verdict": verdict,
        "barcode_check": {"valid": bc_valid, "format": bc_fmt, "gs1_region": gs1_country},
        "fssai_check": fssai_check,
        "expiry_check": {"status": expiry_status, "days_remaining": days_remaining},
        "batch_recall_match": recalled_info,
        "qr_verification": qr_status,
        "visual_similarity": visual_sim,
        "anomalies": anomalies,
    }
