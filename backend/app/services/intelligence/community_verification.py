"""Community-Driven Product Correction & Verification System.

Supports image-evidence-backed edits, contributor reputation tracking,
revision history, expert moderation, and confidence-based approval.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

CONTRIBUTOR_REPUTATION: Dict[str, Dict[str, Any]] = {
    "expert_rd_01": {"role": "expert_dietitian", "reputation_score": 98, "verified_edits": 142},
    "community_user_01": {"role": "contributor", "reputation_score": 68, "verified_edits": 11},
}

CORRECTION_REVISIONS: List[Dict[str, Any]] = []


def submit_community_correction(
    product_id: str,
    contributor_id: str,
    field_name: str,
    proposed_value: Any,
    image_evidence_uri: Optional[str] = None,
    ocr_match_confidence: float = 0.0,
    note: str = "",
) -> Dict[str, Any]:
    """Submit a product correction with confidence-based auto/expert routing and revision history."""
    profile = CONTRIBUTOR_REPUTATION.setdefault(
        contributor_id,
        {"role": "contributor", "reputation_score": 45, "verified_edits": 0},
    )
    rep = profile["reputation_score"]
    has_photo = bool(image_evidence_uri)

    # Compute transparent approval confidence (0.0 - 1.0)
    approval_conf = (rep / 100.0) * 0.45 + (0.30 if has_photo else 0.0) + max(0.0, min(1.0, ocr_match_confidence)) * 0.25
    approval_conf = round(approval_conf, 3)

    if profile["role"].startswith("expert_") or (approval_conf >= 0.85 and has_photo):
        status = "auto_approved_high_confidence"
        profile["verified_edits"] += 1
        profile["reputation_score"] = min(100, rep + 2)
    elif has_photo:
        status = "queued_for_expert_moderation"
    else:
        status = "needs_image_evidence"

    revision = {
        "revision_id": f"rev_{uuid.uuid4().hex[:10]}",
        "product_id": product_id,
        "contributor_id": contributor_id,
        "contributor_role": profile["role"],
        "contributor_reputation": profile["reputation_score"],
        "field_name": field_name,
        "proposed_value": proposed_value,
        "image_evidence_attached": has_photo,
        "approval_confidence": approval_conf,
        "status": status,
        "note": note,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    CORRECTION_REVISIONS.append(revision)
    return revision


def get_revision_history(product_id: str) -> List[Dict[str, Any]]:
    return [r for r in CORRECTION_REVISIONS if r["product_id"] == product_id]
