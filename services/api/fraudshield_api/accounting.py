"""IS-09 / FSC-02 Quota admission thresholds, atomic reservations, and monotonic settlement."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.engine import Connection

from fraudshield_domain import canonical_json_bytes, sha256_hex

from .db import LockClass, LockOrderTracker
from .errors import ApiError

STALE_CUTOFF_HOURS = 24
COSTLY_RATIO_CAP = Decimal("0.80")
WARNING_RATIO = Decimal("0.60")
READ_ONLY_RATIO = Decimal("0.90")
STATIC_ONLY_RATIO = Decimal("1.00")


@dataclass(frozen=True, slots=True)
class ThresholdState:
    band: str
    utilization: Decimal | None
    allow_costly: bool
    allow_heavy_export: bool
    allow_bounded_read: bool
    stale_or_unknown: bool
    reason: str


@dataclass(frozen=True, slots=True)
class ReservationReceipt:
    reservation_id: UUID
    resource: str
    period_start: datetime
    scope_key: str
    amount: Decimal
    projected_utilization: Decimal
    threshold_state: ThresholdState


@dataclass(frozen=True, slots=True)
class SettlementReceipt:
    reservation_id: UUID
    state: str
    amount: Decimal
    actual_consumed: Decimal
    overrun: Decimal
    unused: Decimal
    delta_applied: Decimal
    settlement_revision: int
    duplicate: bool


def evaluate_threshold_band(
    *,
    used: Decimal | None,
    reserved: Decimal | None,
    limit_value: Decimal | None,
    reconciled_at: datetime | None,
    now: datetime | None = None,
    extra_amount: Decimal = Decimal("0"),
) -> ThresholdState:
    """Evaluate R03 §36 threshold state (59/60/79/80/90/100% and >24h stale/unknown guard)."""
    ref_now = now or datetime.now(timezone.utc)
    if (
        used is None
        or reserved is None
        or limit_value is None
        or limit_value <= 0
        or reconciled_at is None
        or (ref_now - reconciled_at) > timedelta(hours=STALE_CUTOFF_HOURS)
    ):
        return ThresholdState(
            band="STALE_OR_UNKNOWN",
            utilization=None,
            allow_costly=False,
            allow_heavy_export=False,
            allow_bounded_read=True,
            stale_or_unknown=True,
            reason="Quota meter missing, zero limit, or cutoff stale >24h",
        )

    projected = (used + reserved + extra_amount) / limit_value
    if projected >= STATIC_ONLY_RATIO:
        return ThresholdState(
            band="STATIC_ONLY",
            utilization=projected,
            allow_costly=False,
            allow_heavy_export=False,
            allow_bounded_read=False,
            stale_or_unknown=False,
            reason="Utilization >=100%: static fallback only",
        )
    if projected >= READ_ONLY_RATIO:
        return ThresholdState(
            band="READ_ONLY_LIMITED",
            utilization=projected,
            allow_costly=False,
            allow_heavy_export=False,
            allow_bounded_read=True,
            stale_or_unknown=False,
            reason="Utilization >=90%: limited read/static summary only",
        )
    if projected >= COSTLY_RATIO_CAP:
        return ThresholdState(
            band="COSTLY_DENIED",
            utilization=projected,
            allow_costly=False,
            allow_heavy_export=False,
            allow_bounded_read=True,
            stale_or_unknown=False,
            reason="Projected utilization >=80%: costly writes denied",
        )
    if projected >= WARNING_RATIO:
        return ThresholdState(
            band="WARNING",
            utilization=projected,
            allow_costly=True,
            allow_heavy_export=False,
            allow_bounded_read=True,
            stale_or_unknown=False,
            reason="Utilization >=60%: warning band, heavy exports restricted",
        )
    return ThresholdState(
        band="NORMAL",
        utilization=projected,
        allow_costly=True,
        allow_heavy_export=True,
        allow_bounded_read=True,
        stale_or_unknown=False,
        reason="Utilization <60%: normal admission",
    )


def ensure_counter(
    conn: Connection,
    *,
    resource: str,
    period_start: datetime,
    scope_key: str,
    limit_value: Decimal,
    reconciled_at: datetime | None = None,
) -> None:
    """Create quota counter row if missing without resetting existing counters."""
    conn.execute(
        text(
            """
            INSERT INTO fs_private.quota_counters (
                resource, period_start, scope_key, used, reserved, limit_value, reconciled_at
            ) VALUES (
                :resource, :period_start, :scope_key, 0, 0, :limit_value, COALESCE(:reconciled_at, now())
            )
            ON CONFLICT (resource, period_start, scope_key) DO NOTHING
            """
        ),
        {
            "resource": resource,
            "period_start": period_start,
            "scope_key": scope_key,
            "limit_value": limit_value,
            "reconciled_at": reconciled_at,
        },
    )


def _lock_counter_row(
    conn: Connection,
    tracker: LockOrderTracker,
    *,
    resource: str,
    period_start: datetime,
    scope_key: str,
) -> dict[str, Any] | None:
    lock_cls = LockClass.GLOBAL_QUOTA if scope_key == "global" else LockClass.SCOPED_QUOTA
    tracker.acquire(lock_cls, f"quota_counter:{resource}:{period_start.isoformat()}:{scope_key}")
    row = (
        conn.execute(
            text(
                """
                SELECT resource, period_start, scope_key, used, reserved, limit_value, reconciled_at, version
                  FROM fs_private.quota_counters
                 WHERE resource = :resource AND period_start = :period_start AND scope_key = :scope_key
                 FOR UPDATE
                """
            ),
            {"resource": resource, "period_start": period_start, "scope_key": scope_key},
        )
        .mappings()
        .first()
    )
    return dict(row) if row is not None else None


def reserve_quota(
    conn: Connection,
    tracker: LockOrderTracker,
    *,
    scope_id: UUID | None,
    replay_id: UUID | None = None,
    request_id: UUID | None = None,
    operation: str,
    resource: str,
    period_start: datetime,
    scope_key: str,
    amount: Decimal,
    epoch: int = 1,
    ttl_seconds: int = 60,
    now: datetime | None = None,
) -> ReservationReceipt:
    """Reserve quota atomically under §36 lock order, failing closed at >=80% or stale/unknown."""
    if amount < 0:
        raise ValueError("Reservation amount must be >= 0")

    counter = _lock_counter_row(
        conn, tracker, resource=resource, period_start=period_start, scope_key=scope_key
    )
    ref_now = now or datetime.now(timezone.utc)
    if counter is None:
        state = evaluate_threshold_band(
            used=None, reserved=None, limit_value=None, reconciled_at=None, now=ref_now, extra_amount=amount
        )
        raise ApiError(
            status_code=429,
            code="RESOURCE_BUDGET_EXHAUSTED",
            message=state.reason,
            retryable=False,
        )

    used = Decimal(counter["used"])
    reserved = Decimal(counter["reserved"])
    limit_value = Decimal(counter["limit_value"])
    state = evaluate_threshold_band(
        used=used,
        reserved=reserved,
        limit_value=limit_value,
        reconciled_at=counter["reconciled_at"],
        now=ref_now,
        extra_amount=amount,
    )
    if not state.allow_costly:
        raise ApiError(
            status_code=429,
            code="RESOURCE_BUDGET_EXHAUSTED",
            message=state.reason,
            retryable=False,
            retry_after=60,
        )

    res_id = uuid4()
    res_lock_cls = LockClass.GLOBAL_QUOTA if scope_key == "global" else LockClass.SCOPED_QUOTA
    tracker.acquire(res_lock_cls, f"quota_reservation:{res_id}")

    conn.execute(
        text(
            """
            UPDATE fs_private.quota_counters
               SET reserved = reserved + :amount,
                   version = version + 1
             WHERE resource = :resource AND period_start = :period_start AND scope_key = :scope_key
            """
        ),
        {
            "amount": amount,
            "resource": resource,
            "period_start": period_start,
            "scope_key": scope_key,
        },
    )

    conn.execute(
        text(
            """
            INSERT INTO fs_private.quota_reservations (
                id, scope_id, replay_id, request_id, operation, resource, period_start, scope_key,
                amount, actual_consumed, accounted_amount, settlement_revision, epoch, expires_at, state
            ) VALUES (
                :id, :scope_id, :replay_id, :request_id, :operation, :resource, :period_start, :scope_key,
                :amount, 0, 0, 0, :epoch, :expires_at, 'RESERVED'
            )
            """
        ),
        {
            "id": str(res_id),
            "scope_id": str(scope_id) if scope_id is not None else None,
            "replay_id": str(replay_id) if replay_id is not None else None,
            "request_id": str(request_id) if request_id is not None else None,
            "operation": operation,
            "resource": resource,
            "period_start": period_start,
            "scope_key": scope_key,
            "amount": amount,
            "epoch": epoch,
            "expires_at": ref_now + timedelta(seconds=ttl_seconds),
        },
    )
    assert state.utilization is not None
    return ReservationReceipt(
        reservation_id=res_id,
        resource=resource,
        period_start=period_start,
        scope_key=scope_key,
        amount=amount,
        projected_utilization=state.utilization,
        threshold_state=state,
    )


def expire_reservation(
    conn: Connection,
    tracker: LockOrderTracker,
    *,
    reservation_id: UUID,
    provisional_debit: Decimal | None = None,
) -> SettlementReceipt:
    """Expire an open reservation once and book conservative provisional consumption (F-A02)."""
    existing = (
        conn.execute(
            text(
                """
                SELECT resource, period_start, scope_key, scope_id
                  FROM fs_private.quota_reservations
                 WHERE id = :id
                """
            ),
            {"id": str(reservation_id)},
        )
        .mappings()
        .first()
    )
    if existing is None:
        raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Reservation not found")

    _lock_counter_row(
        conn,
        tracker,
        resource=existing["resource"],
        period_start=existing["period_start"],
        scope_key=existing["scope_key"],
    )
    lock_cls = LockClass.GLOBAL_QUOTA if existing["scope_key"] == "global" else LockClass.SCOPED_QUOTA
    tracker.acquire(lock_cls, f"quota_reservation:{reservation_id}")

    row = (
        conn.execute(
            text(
                """
                SELECT id, scope_id, resource, period_start, scope_key, amount, actual_consumed,
                       accounted_amount, overrun, unused, settlement_revision, state
                  FROM fs_private.quota_reservations
                 WHERE id = :id
                 FOR UPDATE
                """
            ),
            {"id": str(reservation_id)},
        )
        .mappings()
        .one()
    )

    if row["state"] != "RESERVED":
        return SettlementReceipt(
            reservation_id=reservation_id,
            state=row["state"],
            amount=Decimal(row["amount"]),
            actual_consumed=Decimal(row["actual_consumed"]),
            overrun=Decimal(row["overrun"]),
            unused=Decimal(row["unused"]),
            delta_applied=Decimal("0"),
            settlement_revision=int(row["settlement_revision"]),
            duplicate=True,
        )

    amount = Decimal(row["amount"])
    prov = amount if provisional_debit is None else max(Decimal("0"), provisional_debit)
    prev_accounted = Decimal(row["accounted_amount"])
    delta = prov - prev_accounted

    conn.execute(
        text(
            """
            UPDATE fs_private.quota_counters
               SET reserved = reserved - :amount,
                   used = used + :delta,
                   version = version + 1
             WHERE resource = :resource AND period_start = :period_start AND scope_key = :scope_key
            """
        ),
        {
            "amount": amount,
            "delta": delta,
            "resource": row["resource"],
            "period_start": row["period_start"],
            "scope_key": row["scope_key"],
        },
    )

    updated = (
        conn.execute(
            text(
                """
                UPDATE fs_private.quota_reservations
                   SET state = 'EXPIRED',
                       actual_consumed = :prov,
                       accounted_amount = :prov,
                       updated_at = now()
                 WHERE id = :id
                RETURNING state, amount, actual_consumed, overrun, unused, settlement_revision
                """
            ),
            {"id": str(reservation_id), "prov": prov},
        )
        .mappings()
        .one()
    )

    conn.execute(
        text(
            """
            INSERT INTO fs_private.usage_metrics (
                id, scope_id, resource, interval_start, value, unit, source, reservation_id, observation_revision
            ) VALUES (
                :id, :scope_id, :resource, :interval_start, :val, 'units', 'expiry_provisional', :res_id, NULL
            )
            """
        ),
        {
            "id": str(uuid4()),
            "scope_id": str(row["scope_id"]) if row["scope_id"] is not None else None,
            "resource": row["resource"],
            "interval_start": row["period_start"],
            "val": prov,
            "res_id": str(reservation_id),
        },
    )

    return SettlementReceipt(
        reservation_id=reservation_id,
        state=updated["state"],
        amount=Decimal(updated["amount"]),
        actual_consumed=Decimal(updated["actual_consumed"]),
        overrun=Decimal(updated["overrun"]),
        unused=Decimal(updated["unused"]),
        delta_applied=delta,
        settlement_revision=int(updated["settlement_revision"]),
        duplicate=False,
    )


def settle_reservation(
    conn: Connection,
    tracker: LockOrderTracker,
    *,
    reservation_id: UUID,
    actual_consumed: Decimal,
    observation_revision: int,
    source: str = "measured_runtime",
    unit: str = "units",
    correlation_id: UUID | None = None,
    payload_metadata: dict[str, Any] | None = None,
) -> SettlementReceipt:
    """Settle reservation with monotone revision checks, single reserve release, and overrun recording."""
    if actual_consumed < 0:
        raise ApiError(status_code=422, code="VALIDATION_ERROR", message="actual_consumed must be >= 0")
    if isinstance(observation_revision, bool) or observation_revision < 1:
        raise ApiError(status_code=422, code="VALIDATION_ERROR", message="observation_revision must be >= 1")

    existing = (
        conn.execute(
            text(
                """
                SELECT resource, period_start, scope_key, scope_id
                  FROM fs_private.quota_reservations
                 WHERE id = :id
                """
            ),
            {"id": str(reservation_id)},
        )
        .mappings()
        .first()
    )
    if existing is None:
        raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Reservation not found")

    _lock_counter_row(
        conn,
        tracker,
        resource=existing["resource"],
        period_start=existing["period_start"],
        scope_key=existing["scope_key"],
    )
    lock_cls = LockClass.GLOBAL_QUOTA if existing["scope_key"] == "global" else LockClass.SCOPED_QUOTA
    tracker.acquire(lock_cls, f"quota_reservation:{reservation_id}")

    row = (
        conn.execute(
            text(
                """
                SELECT id, scope_id, resource, period_start, scope_key, amount, actual_consumed,
                       accounted_amount, overrun, unused, settlement_revision, state
                  FROM fs_private.quota_reservations
                 WHERE id = :id
                 FOR UPDATE
                """
            ),
            {"id": str(reservation_id)},
        )
        .mappings()
        .one()
    )

    payload_digest = sha256_hex(
        canonical_json_bytes(
            {
                "reservation_id": str(reservation_id),
                "observation_revision": observation_revision,
                "actual_consumed": str(actual_consumed.normalize()),
                "source": source,
                "unit": unit,
                "metadata": payload_metadata or {},
            }
        )
    )

    existing_obs = (
        conn.execute(
            text(
                """
                SELECT payload_digest
                  FROM fs_private.usage_metrics
                 WHERE reservation_id = :res_id AND observation_revision = :rev
                """
            ),
            {"res_id": str(reservation_id), "rev": observation_revision},
        )
        .mappings()
        .first()
    )
    if existing_obs is not None:
        if existing_obs["payload_digest"] == payload_digest:
            return SettlementReceipt(
                reservation_id=reservation_id,
                state=row["state"],
                amount=Decimal(row["amount"]),
                actual_consumed=Decimal(row["actual_consumed"]),
                overrun=Decimal(row["overrun"]),
                unused=Decimal(row["unused"]),
                delta_applied=Decimal("0"),
                settlement_revision=int(row["settlement_revision"]),
                duplicate=True,
            )
        raise ApiError(
            status_code=409,
            code="IDEMPOTENCY_CONFLICT",
            message="Conflicting observation payload for same (reservation_id, observation_revision)",
        )

    if observation_revision <= int(row["settlement_revision"]):
        raise ApiError(
            status_code=409,
            code="VERSION_CONFLICT",
            message=f"Stale observation_revision {observation_revision} <= {row['settlement_revision']}",
        )

    amount = Decimal(row["amount"])
    prev_accounted = Decimal(row["accounted_amount"])
    release_reserved = amount if row["state"] == "RESERVED" else Decimal("0")
    delta = actual_consumed - prev_accounted
    new_state = "CONSUMED" if row["state"] in {"RESERVED", "CONSUMED"} else row["state"]

    updated_counter = (
        conn.execute(
            text(
                """
                UPDATE fs_private.quota_counters
                   SET reserved = reserved - :release_reserved,
                       used = used + :delta,
                       version = version + 1
                 WHERE resource = :resource AND period_start = :period_start AND scope_key = :scope_key
                RETURNING used, reserved, limit_value
                """
            ),
            {
                "release_reserved": release_reserved,
                "delta": delta,
                "resource": row["resource"],
                "period_start": row["period_start"],
                "scope_key": row["scope_key"],
            },
        )
        .mappings()
        .one()
    )

    updated_res = (
        conn.execute(
            text(
                """
                UPDATE fs_private.quota_reservations
                   SET state = :new_state,
                       actual_consumed = :actual_consumed,
                       accounted_amount = :actual_consumed,
                       settlement_revision = :rev,
                       updated_at = now()
                 WHERE id = :id
                RETURNING state, amount, actual_consumed, overrun, unused, settlement_revision
                """
            ),
            {
                "id": str(reservation_id),
                "new_state": new_state,
                "actual_consumed": actual_consumed,
                "rev": observation_revision,
            },
        )
        .mappings()
        .one()
    )

    conn.execute(
        text(
            """
            INSERT INTO fs_private.usage_metrics (
                id, scope_id, resource, interval_start, value, unit, source,
                reservation_id, observation_revision, payload_digest
            ) VALUES (
                :id, :scope_id, :resource, :interval_start, :val, :unit, :source,
                :res_id, :rev, :digest
            )
            """
        ),
        {
            "id": str(uuid4()),
            "scope_id": str(row["scope_id"]) if row["scope_id"] is not None else None,
            "resource": row["resource"],
            "interval_start": row["period_start"],
            "val": actual_consumed,
            "unit": unit,
            "source": source,
            "res_id": str(reservation_id),
            "rev": observation_revision,
            "digest": payload_digest,
        },
    )

    overrun_val = Decimal(updated_res["overrun"])
    used_now = Decimal(updated_counter["used"])
    limit_now = Decimal(updated_counter["limit_value"])
    if overrun_val > 0 or (limit_now > 0 and (used_now / limit_now) >= COSTLY_RATIO_CAP):
        conn.execute(
            text(
                """
                INSERT INTO fs_private.system_events (
                    id, scope_id, severity, event_type, correlation_id, redacted_details
                ) VALUES (
                    :id, :scope_id, 'HIGH', 'QUOTA_OVERRUN_OR_THRESHOLD', :corr_id, CAST(:details AS jsonb)
                )
                """
            ),
            {
                "id": str(uuid4()),
                "scope_id": str(row["scope_id"]) if row["scope_id"] is not None else None,
                "corr_id": str(correlation_id or uuid4()),
                "details": json.dumps(
                    {
                        "resource": row["resource"],
                        "reservation_id": str(reservation_id),
                        "overrun": str(overrun_val),
                        "used": str(used_now),
                        "limit_value": str(limit_now),
                    }
                ),
            },
        )

    return SettlementReceipt(
        reservation_id=reservation_id,
        state=updated_res["state"],
        amount=Decimal(updated_res["amount"]),
        actual_consumed=Decimal(updated_res["actual_consumed"]),
        overrun=overrun_val,
        unused=Decimal(updated_res["unused"]),
        delta_applied=delta,
        settlement_revision=int(updated_res["settlement_revision"]),
        duplicate=False,
    )
