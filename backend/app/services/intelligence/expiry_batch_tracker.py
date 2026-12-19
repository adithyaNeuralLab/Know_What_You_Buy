"""Smart Expiry & Batch Tracking System."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from app.services.intelligence.authenticity_verifier import RECALLED_BATCHES

TRACKED_PANTRY_BATCHES: List[Dict[str, Any]] = []


def _parse_date(val: str) -> date:
    return datetime.strptime(val.strip(), "%Y-%m-%d").date()


def evaluate_batch_and_expiry(
    barcode: str,
    product_name: str,
    batch_number: str,
    mfg_date: str,
    expiry_date: str,
    today: Optional[date] = None,
    store: bool = False,
) -> Dict[str, Any]:
    """Track manufacturing/expiry dates, shelf-life % left, reminders, and recall match."""
    ref_today = today or date.today()
    mfg = _parse_date(mfg_date)
    exp = _parse_date(expiry_date)
    total_days = max(1, (exp - mfg).days)
    remaining_days = (exp - ref_today).days
    pct_remaining = round(max(0.0, min(100.0, (remaining_days / total_days) * 100.0)), 1)

    bn = batch_number.strip().upper()
    recall = RECALLED_BATCHES.get(bn)

    if recall:
        status = "recalled_do_not_use"
        reminder = f"URGENT RECALL ({recall['agency']}): {recall['reason']}"
    elif remaining_days < 0:
        status = "expired"
        reminder = f"Expired {abs(remaining_days)} day(s) ago — discard safely."
    elif remaining_days <= 14:
        status = "expiring_imminently"
        reminder = f"Expires in {remaining_days} day(s) — prioritize use soon."
    elif remaining_days <= 45:
        status = "expiring_soon"
        reminder = f"Expires in {remaining_days} day(s); reminder set for 7 days before expiry."
    else:
        status = "fresh"
        reminder = f"Safe shelf life remaining ({remaining_days} days / {pct_remaining}%)."

    record = {
        "barcode": barcode,
        "product_name": product_name,
        "batch_number": bn,
        "mfg_date": mfg.isoformat(),
        "expiry_date": exp.isoformat(),
        "days_remaining": remaining_days,
        "shelf_life_remaining_pct": pct_remaining,
        "status": status,
        "recalled": recall is not None,
        "recall_details": recall,
        "reminder_message": reminder,
    }
    if store:
        TRACKED_PANTRY_BATCHES.append(record)
    return record
