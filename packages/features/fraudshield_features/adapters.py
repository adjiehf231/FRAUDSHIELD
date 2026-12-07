"""Canonical dataset adapters (DS-A, DS-B, DS-C), quality quarantine, and Q13 chronological leakage checks (Gate G3)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from typing import Any, Iterable, Sequence

SUPPORTED_DATASETS = frozenset({"DS-A", "DS-B", "DS-C"})


@dataclass(frozen=True, slots=True)
class AdapterRow:
    """Normalized chronological event record produced by DS-A/B/C adapters."""

    dataset_code: str
    source_order: int
    event_ts: datetime
    customer_id: str
    amount: float
    is_fraud: int
    available_at: datetime


@dataclass(frozen=True, slots=True)
class QualitySummary:
    """Deterministic data quality and quarantine summary for Gate G3."""

    dataset_code: str
    total_rows: int
    accepted_rows: int
    quarantined_rows: int
    quarantine_reasons: tuple[str, ...]
    manifest_sha256: str


def _parse_utc(raw: Any) -> datetime | None:
    if isinstance(raw, datetime):
        if raw.tzinfo is None or raw.utcoffset() is None:
            return None
        return raw.astimezone(timezone.utc)
    if isinstance(raw, str) and raw.strip():
        try:
            dt = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
            if dt.tzinfo is None or dt.utcoffset() is None:
                return None
            return dt.astimezone(timezone.utc)
        except ValueError:
            return None
    return None


def adapt_dataset_rows(dataset_code: str, raw_rows: Iterable[dict[str, Any]]) -> tuple[list[AdapterRow], QualitySummary]:
    """Normalize DS-A, DS-B, or DS-C raw rows with strict quarantine on invalid/duplicate records."""
    if dataset_code not in SUPPORTED_DATASETS:
        raise ValueError(f"Unsupported dataset_code {dataset_code!r}; expected one of {sorted(SUPPORTED_DATASETS)}")

    accepted: list[AdapterRow] = []
    reasons: list[str] = []
    seen_orders: set[int] = set()
    total = 0

    for idx, row in enumerate(raw_rows):
        total += 1
        try:
            if dataset_code == "DS-A":
                order = int(row["TransactionID"])
                amt = float(row["TransactionAmt"])
                cust = str(row["card1"]).strip()
                fraud = int(row["isFraud"])
                base_ts = _parse_utc(row.get("event_ts")) or (
                    datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=int(row["TransactionDT"]))
                )
            elif dataset_code == "DS-B":
                order = int(row["step_order"])
                amt = float(row["amount"])
                cust = str(row["nameOrig"]).strip()
                fraud = int(row["isFraud"])
                base_ts = _parse_utc(row.get("event_ts")) or (
                    datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(hours=int(row["step"]), minutes=order % 60)
                )
            else:  # DS-C
                order = int(row["seq_id"])
                amt = float(row["Amount"])
                cust = str(row.get("account_id") or f"DS-C-{order % 100:03d}").strip()
                fraud = int(row["Class"])
                base_ts = _parse_utc(row.get("event_ts")) or (
                    datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=int(row["Time"]))
                )

            avail_ts = _parse_utc(row.get("available_at")) or (base_ts + timedelta(hours=24))
            if not cust or not math.isfinite(amt) or amt <= 0.0 or fraud not in (0, 1):
                reasons.append(f"row[{idx}]:INVALID_FIELD")
                continue
            if order in seen_orders:
                reasons.append(f"row[{idx}]:DUPLICATE_ORDER")
                continue
            seen_orders.add(order)
            accepted.append(
                AdapterRow(
                    dataset_code=dataset_code,
                    source_order=order,
                    event_ts=base_ts,
                    customer_id=cust,
                    amount=amt,
                    is_fraud=fraud,
                    available_at=avail_ts,
                )
            )
        except (KeyError, TypeError, ValueError):
            reasons.append(f"row[{idx}]:SCHEMA_ERROR")

    accepted.sort(key=lambda r: (r.event_ts, r.source_order))
    digest = hashlib.sha256(
        json.dumps(
            {
                "dataset_code": dataset_code,
                "accepted": len(accepted),
                "quarantined": len(reasons),
                "orders": [r.source_order for r in accepted],
            },
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()

    return accepted, QualitySummary(
        dataset_code=dataset_code,
        total_rows=total,
        accepted_rows=len(accepted),
        quarantined_rows=len(reasons),
        quarantine_reasons=tuple(reasons),
        manifest_sha256=digest,
    )


def validate_chronological_split(
    train: Sequence[AdapterRow],
    val: Sequence[AdapterRow],
    holdout: Sequence[AdapterRow],
    *,
    cutoff_ts: datetime | None = None,
) -> dict[str, Any]:
    """Enforce Q13 chronological split ordering and mature-label availability (zero future leakage)."""
    if not train or not val or not holdout:
        raise ValueError("Train, validation, and holdout splits must all be non-empty")

    max_train = max(r.event_ts for r in train)
    min_val = min(r.event_ts for r in val)
    max_val = max(r.event_ts for r in val)
    min_hold = min(r.event_ts for r in holdout)

    if not (max_train < min_val and max_val < min_hold):
        raise ValueError(
            f"Q13 chronological split violation: train_max={max_train.isoformat()} "
            f"val=[{min_val.isoformat()}..{max_val.isoformat()}] holdout_min={min_hold.isoformat()}"
        )

    if cutoff_ts is not None:
        cutoff_utc = _parse_utc(cutoff_ts)
        if cutoff_utc is None:
            raise ValueError("cutoff_ts must be timezone-aware UTC")
        immature_train = [r.source_order for r in train if r.available_at > cutoff_utc]
        if immature_train:
            raise ValueError(f"Q13 future label leakage in train split at cutoff: {immature_train}")

    return {
        "q13_passed": True,
        "train_count": len(train),
        "val_count": len(val),
        "holdout_count": len(holdout),
        "boundary_train_to_val": max_train.isoformat(),
        "boundary_val_to_holdout": max_val.isoformat(),
    }
