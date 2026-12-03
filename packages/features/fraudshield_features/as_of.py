"""Point-in-time feature extractor and input quarantine checks shared by offline & online paths (TC-06, T01, V06)."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import math
import struct
from typing import Any, Iterable, Sequence

FEATURE_ORDER = ("amount", "prior_count_24h")

PROHIBITED_LABEL_KEYS = frozenset(
    {
        "analyst_disposition",
        "feedback_label",
        "fraud_label",
        "ground_truth",
        "is_fraud",
        "label",
        "scenario_id",
        "source_truth",
        "target",
        "truth",
        "y",
    }
)


class FeatureQuarantineError(ValueError):
    """Raised when input payload fails schema, numeric, finite, or label-leakage guards."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class HistoricalEvent:
    """Committed transaction event record partitioned strictly by (scope_id, customer_id)."""

    scope_id: str
    customer_id: str
    event_ts: datetime
    source_order: int
    amount: float
    committed: bool = True


@dataclass(frozen=True, slots=True)
class LabelRecord:
    """Delayed ground-truth label event gated by simulation availability clock."""

    scope_id: str
    customer_id: str
    source_order: int
    is_fraud: int
    available_at: datetime


def _ensure_aware_utc(ts: datetime) -> datetime:
    """Validate aware datetime and normalize to UTC before arithmetic to avoid DST wall-clock drift."""
    if not isinstance(ts, datetime) or ts.tzinfo is None or ts.utcoffset() is None:
        raise FeatureQuarantineError("INVALID_TIMESTAMP", "Timestamps must be timezone-aware UTC datetimes")
    return ts.astimezone(timezone.utc)


def _check_prohibited_or_extra_keys(keys: Iterable[str]) -> None:
    lower_to_raw = {str(k).strip().lower(): str(k) for k in keys}
    leaked = sorted(lower_to_raw[k] for k in lower_to_raw if k in PROHIBITED_LABEL_KEYS)
    if leaked:
        raise FeatureQuarantineError("PROHIBITED_LABEL_INPUT", f"Prohibited label/metadata keys supplied: {leaked}")


def _to_finite_float32_compatible(field_name: str, val: Any) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise FeatureQuarantineError("INVALID_NUMERIC_VALUE", f"{field_name} must be numeric; got {val!r}")
    try:
        fval = float(val)
        if not math.isfinite(fval):
            raise FeatureQuarantineError("INVALID_NUMERIC_VALUE", f"{field_name} must be finite; got {val!r}")
        # Prevent float64 -> float32 silent overflow into inf inside XGBoost DMatrix.
        struct.pack("!f", fval)
    except OverflowError as exc:
        raise FeatureQuarantineError(
            "INVALID_NUMERIC_VALUE", f"{field_name} exceeds finite IEEE-754 float32 bounds; got {val!r}"
        ) from exc
    return fval


def validate_raw_features(
    payload: dict[str, Any],
    *,
    expected_order: Sequence[str] = FEATURE_ORDER,
) -> tuple[float, float]:
    """Validate ordered [amount, prior_count_24h] feature dict and quarantine unsafe/prohibited inputs."""
    if not isinstance(payload, dict):
        raise FeatureQuarantineError("INVALID_FEATURE_SCHEMA", "Payload must be a mapping")

    _check_prohibited_or_extra_keys(payload.keys())

    if tuple(payload.keys()) != tuple(expected_order):
        raise FeatureQuarantineError(
            "INVALID_FEATURE_SCHEMA",
            f"Feature keys/order must match {tuple(expected_order)}; got {tuple(payload.keys())}",
        )

    amount = _to_finite_float32_compatible("amount", payload["amount"])
    prior_count_val = _to_finite_float32_compatible("prior_count_24h", payload["prior_count_24h"])

    if amount < 0.0:
        raise FeatureQuarantineError("INVALID_NUMERIC_VALUE", f"amount must be >= 0; got {amount!r}")
    if prior_count_val < 0.0 or not prior_count_val.is_integer():
        raise FeatureQuarantineError(
            "INVALID_NUMERIC_VALUE", f"prior_count_24h must be non-negative int; got {payload['prior_count_24h']!r}"
        )

    return amount, float(int(prior_count_val))


def compute_prior_count_24h(
    history_events: Iterable[HistoricalEvent],
    *,
    scope_id: str,
    customer_id: str,
    event_ts: datetime,
    source_order: int,
) -> int:
    """Count strictly prior committed events within (event_ts - 24h, event_ts] and before source_order (T01)."""
    if isinstance(source_order, bool) or not isinstance(source_order, int) or source_order < 0:
        raise FeatureQuarantineError("INVALID_NUMERIC_VALUE", f"source_order must be non-negative int; got {source_order!r}")

    ref_ts = _ensure_aware_utc(event_ts)
    lower_bound = ref_ts - timedelta(hours=24)

    count = 0
    for evt in history_events:
        if evt.scope_id != scope_id or evt.customer_id != customer_id or not evt.committed:
            continue
        hist_ts = _ensure_aware_utc(evt.event_ts)
        # T01 specification: exact lower bound (t - 24h) excluded; current & future source_order excluded.
        if lower_bound < hist_ts <= ref_ts and (hist_ts, evt.source_order) < (ref_ts, source_order):
            count += 1
    return count


def build_as_of_feature_vector(
    *,
    scope_id: str,
    customer_id: str,
    amount: Any,
    event_ts: datetime,
    source_order: int,
    history_events: Iterable[HistoricalEvent],
    extra_fields: dict[str, Any] | None = None,
) -> tuple[float, float]:
    """Construct and validate [amount, prior_count_24h] identically for offline & online scoring."""
    if extra_fields:
        _check_prohibited_or_extra_keys(extra_fields.keys())
        raise FeatureQuarantineError(
            "INVALID_FEATURE_SCHEMA",
            f"Unrecognized extra feature fields supplied: {sorted(extra_fields.keys())}",
        )

    prior_count = compute_prior_count_24h(
        history_events,
        scope_id=scope_id,
        customer_id=customer_id,
        event_ts=event_ts,
        source_order=source_order,
    )
    return validate_raw_features({"amount": amount, "prior_count_24h": prior_count})


def filter_available_labels(
    labels: Iterable[LabelRecord],
    *,
    scope_id: str,
    sim_clock: datetime,
) -> list[LabelRecord]:
    """Return only delayed labels released on or before sim_clock within scope_id (T01 t+1h guard)."""
    clock_ts = _ensure_aware_utc(sim_clock)
    return [
        lbl
        for lbl in labels
        if lbl.scope_id == scope_id and _ensure_aware_utc(lbl.available_at) <= clock_ts
    ]
