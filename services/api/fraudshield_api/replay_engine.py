"""IS-01..IS-05, IS-07, IS-08, IS-14 Transactional replay, fencing, capacity, outbox/inbox, and governance."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
from pathlib import Path
from typing import Any, Callable
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.engine import Connection

from fraudshield_domain import (
    ACTION_REVIEW,
    BundleActivationError,
    RegistryPointer,
    STATUS_PAUSED_CAPACITY,
    STATUS_PAUSED_UNAVAILABLE,
    STATUS_SCORED,
    STATUS_UNSCORED,
    canonical_json_bytes,
    compute_approval_target_hash,
    compute_content_hash,
    compute_release_envelope_hash,
    sha256_hex,
    verify_and_activate_bundle,
)
from fraudshield_features import FeatureQuarantineError, HistoricalEvent, compute_prior_count_24h
from fraudshield_serving.runtime import BundleRuntime, ServingResult

from .accounting import ensure_counter, reserve_quota, settle_reservation
from .db import DatabaseManager, LockClass, LockOrderTracker
from .errors import ApiError
from .notifications import NotificationEnvelope, ScopedNotificationBroker
from .security import (
    DEFAULT_CALIBRATION_UUID,
    DEFAULT_DATASET_VERSION_UUID,
    DEFAULT_FEATURE_MANIFEST_UUID,
    DEFAULT_MODEL_VERSION_UUID,
    MODEL_ARTIFACT_SHA256,
    P1_CONTENT_HASH,
    P1_GOLDEN_HASH,
    AuthorizedContext,
)

import os
DEFAULT_BUNDLE_DIR = Path(
    os.environ.get("FS_BUNDLE_DIR")
    or str(Path(__file__).resolve().parents[3] / "artifacts" / "manifests" / "g0b_poc_two_tree_v1")
)
DEFAULT_BASE_TIME = datetime(2026, 1, 2, 12, 0, 0, tzinfo=timezone.utc)


@dataclass(frozen=True, slots=True)
class SourceEventSpec:
    source_order: int
    source_tx_id: str
    customer_key: str
    amount: Any
    unit: str
    event_time: datetime
    prior_history: tuple[tuple[datetime, int, float], ...] = ()
    extra_fields: dict[str, Any] | None = None
    deployed_artifact_hash: str | None = None
    force_inference_fault: bool = False


@dataclass
class FaultInjector:
    """Local-only test injection harness (never exposed on public HTTP schemas)."""

    retryable_fault_orders: set[int] = field(default_factory=set)
    crash_after_order: int | None = None
    drop_response_after_commit: bool = False
    deployed_hash_override: str | None = None
    inference_fault_orders: set[int] = field(default_factory=set)
    on_before_scoring: Callable[[int, UUID], None] | None = None


class _PreCommitCrash(RuntimeError):
    """Simulated worker crash after prefix commit before terminal response."""


def build_default_source_event(scenario_id: str, source_order: int) -> SourceEventSpec:
    """Deterministic registered source generator for F-R01..05 and F-C01."""
    event_time = DEFAULT_BASE_TIME + timedelta(seconds=source_order)
    if scenario_id == "F-C01":
        # Mandatory review capacity vector V05: amount 100000, prior_count_24h=3 -> REVIEW.
        hist = (
            (event_time - timedelta(hours=23), max(1, source_order - 3), 50000.0),
            (event_time - timedelta(hours=2), max(2, source_order - 2), 50000.0),
            (event_time - timedelta(hours=1), max(3, source_order - 1), 50000.0),
        )
        return SourceEventSpec(
            source_order=source_order,
            source_tx_id=f"{scenario_id}-ord-{source_order}",
            customer_key=f"cust-fc01-{source_order}",
            amount=100000.0,
            unit="IDR",
            event_time=event_time,
            prior_history=hist,
        )
    # Default F-R01..F-R05: amount=99999, distinct customer, count=0 -> z=-1, LOW, APPROVE.
    return SourceEventSpec(
        source_order=source_order,
        source_tx_id=f"{scenario_id}-ord-{source_order}",
        customer_key=f"cust-{scenario_id.lower()}-{source_order}",
        amount=99999.0,
        unit="IDR",
        event_time=event_time,
    )


def _utc_day(ref_now: datetime) -> datetime:
    return ref_now.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)


def _utc_interval_hour(ts: datetime) -> datetime:
    return ts.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)


class ReplayAndGovernanceService:
    """Executes replay batches, fencing, capacity approvals, outbox relay, and reconciliation."""

    def __init__(
        self,
        db: DatabaseManager,
        *,
        notifications: ScopedNotificationBroker | None = None,
        bundle_dir: Path = DEFAULT_BUNDLE_DIR,
        daily_scope_event_limit: Decimal = Decimal("500"),
        daily_global_event_limit: Decimal = Decimal("1000"),
    ) -> None:
        self.db = db
        self.notifications = notifications or ScopedNotificationBroker()
        self.daily_scope_event_limit = daily_scope_event_limit
        self.daily_global_event_limit = daily_global_event_limit
        self.runtime = BundleRuntime(environment="local")
        self.runtime.activate_from_directory(bundle_dir)
        self._custom_sources: dict[tuple[UUID, int], SourceEventSpec] = {}

    def register_custom_event(self, run_id: UUID, spec: SourceEventSpec) -> None:
        """Local test harness registration for V01..V08 and invalid/fault fixtures."""
        self._custom_sources[(run_id, spec.source_order)] = spec

    def _resolve_event_spec(self, run_id: UUID, scenario_id: str, source_order: int) -> SourceEventSpec:
        custom = self._custom_sources.get((run_id, source_order))
        if custom is not None:
            return custom
        return build_default_source_event(scenario_id, source_order)

    def start_replay(
        self,
        ctx: AuthorizedContext,
        *,
        scenario_id: str = "F-R01",
        initial_cursor: int = 10,
        active_review_limit: int = 5,
        interval_capacity: int = 5,
        speed: Decimal = Decimal("1.00"),
        idempotency_key: str,
        correlation_id: UUID | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Execute API-007 creating pinned replay_run and initial interval capacity."""
        if initial_cursor < 0 or active_review_limit < 0 or interval_capacity < 0:
            raise ApiError(status_code=422, code="VALIDATION_ERROR", message="Negative replay limits rejected")
        if speed < Decimal("1") or speed > Decimal("5"):
            raise ApiError(status_code=422, code="VALIDATION_ERROR", message="Speed must lie in [1, 5]")

        ref_now = now or datetime.now(timezone.utc)
        corr = correlation_id or uuid4()
        req_digest = sha256_hex(
            canonical_json_bytes(
                {
                    "operation": "API-007",
                    "scenario_id": scenario_id,
                    "initial_cursor": initial_cursor,
                    "active_review_limit": active_review_limit,
                    "interval_capacity": interval_capacity,
                    "speed": str(speed),
                }
            )
        )

        with self.db.tx_context(
            purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject
        ) as (conn, tracker):
            tracker.acquire(LockClass.PRINCIPAL_SCOPE, f"scope:{ctx.scope_id}")
            self._assert_scope_active_locked(conn, ctx.scope_id, ref_now)

            tracker.acquire(LockClass.RUN_LEASE_IDEMP, f"idemp:API-007:{idempotency_key}")
            existing = (
                conn.execute(
                    text(
                        """
                        SELECT digest, status, response
                          FROM fs_private.idempotency_requests
                         WHERE scope_id = :sid AND operation = 'API-007' AND key = :key
                         FOR UPDATE
                        """
                    ),
                    {"sid": str(ctx.scope_id), "key": idempotency_key},
                )
                .mappings()
                .first()
            )
            if existing is not None:
                if existing["digest"] != req_digest:
                    raise ApiError(status_code=409, code="IDEMPOTENCY_CONFLICT", message="API-007 digest conflict")
                if existing["response"] is not None:
                    return dict(existing["response"])

            # Pin currently active bundle pointer from active_pointers.
            ptr = (
                conn.execute(
                    text(
                        """
                        SELECT ma.bundle_id
                          FROM fs_private.active_pointers ap
                          JOIN fs_private.model_activations ma
                            ON ma.scope_id = ap.scope_id AND ma.id = ap.activation_id
                         WHERE ap.scope_id = :sid AND ap.environment = 'LOCAL'
                           AND ap.dataset_profile = 'synthetic_demo'
                        """
                    ),
                    {"sid": str(ctx.scope_id)},
                )
                .mappings()
                .first()
            )
            if ptr is None:
                raise ApiError(status_code=503, code="PAUSED_UNAVAILABLE", message="No active verified bundle pointer")

            active_runs = conn.execute(
                text(
                    """
                    SELECT count(*) FROM fs_private.replay_runs
                     WHERE scope_id = :sid
                       AND state IN ('CREATED', 'RUNNING', 'PAUSED', 'PAUSED_CAPACITY', 'PAUSED_UNAVAILABLE')
                    """
                ),
                {"sid": str(ctx.scope_id)},
            ).scalar_one()
            if int(active_runs) > 0:
                raise ApiError(
                    status_code=409,
                    code="INVALID_STATE",
                    message="Scope already holds an active replay run",
                )

            run_id = uuid4()
            sim_clock = DEFAULT_BASE_TIME + timedelta(seconds=initial_cursor)
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.replay_runs (
                        id, scope_id, session_id, dataset_version_id, bundle_id,
                        state, cursor, simulation_clock, active_review_limit,
                        active_review_count, active_review_reserved, speed, version
                    ) VALUES (
                        :rid, :sid, :sess_id, :dvid, :bid,
                        'CREATED', :cursor, :clock, :arl, 0, 0, :speed, 1
                    )
                    """
                ),
                {
                    "rid": str(run_id),
                    "sid": str(ctx.scope_id),
                    "sess_id": str(ctx.session_id) if ctx.session_id is not None else None,
                    "dvid": str(DEFAULT_DATASET_VERSION_UUID),
                    "bid": str(ptr["bundle_id"]),
                    "cursor": initial_cursor,
                    "clock": sim_clock,
                    "arl": active_review_limit,
                    "speed": speed,
                },
            )

            interval_start = _utc_interval_hour(sim_clock)
            tracker.acquire(LockClass.CAPACITY_APPROVAL, f"review_cap:{run_id}:{interval_start.isoformat()}")
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.review_capacity (
                        scope_id, run_id, interval_start, capacity, extension, used, reserved, version
                    ) VALUES (
                        :sid, :rid, :istart, :cap, 0, 0, 0, 1
                    )
                    """
                ),
                {
                    "sid": str(ctx.scope_id),
                    "rid": str(run_id),
                    "istart": interval_start,
                    "cap": interval_capacity,
                },
            )

            resp = {
                "id": str(run_id),
                "run_id": str(run_id),
                "scope_id": str(ctx.scope_id),
                "bundle_id": str(ptr["bundle_id"]),
                "state": "CREATED",
                "cursor": initial_cursor,
                "simulation_clock": sim_clock.isoformat(),
                "active_review_limit": active_review_limit,
                "active_review_count": 0,
                "interval_capacity": interval_capacity,
                "version": 1,
                "scenario_id": scenario_id,
            }

            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.idempotency_requests (
                        id, scope_id, operation, key, digest, status, run_id,
                        original_cursor, source_manifest, progress, response, epoch, expires_at
                    ) VALUES (
                        :id, :sid, 'API-007', :key, :digest, 'COMPLETED', :rid,
                        :cursor, CAST(:man AS jsonb), '[]'::jsonb, CAST(:resp AS jsonb), 1, :exp
                    )
                    """
                ),
                {
                    "id": str(uuid4()),
                    "sid": str(ctx.scope_id),
                    "key": idempotency_key,
                    "digest": req_digest,
                    "rid": str(run_id),
                    "cursor": initial_cursor,
                    "man": json.dumps({"scenario_id": scenario_id}),
                    "resp": json.dumps(resp),
                    "exp": ref_now + timedelta(hours=24),
                },
            )

            tracker.acquire(LockClass.BUSINESS_AUDIT_OUTBOX, f"audit:{run_id}")
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.audit_logs (
                        id, scope_id, actor_id, action, target_type, target_id, before_after, correlation_id
                    ) VALUES (
                        :id, :sid, :actor, 'REPLAY_STARTED', 'REPLAY_RUN', :rid, CAST(:ba AS jsonb), :corr
                    )
                    """
                ),
                {
                    "id": str(uuid4()),
                    "sid": str(ctx.scope_id),
                    "actor": str(ctx.subject),
                    "rid": str(run_id),
                    "ba": json.dumps({"cursor": initial_cursor, "scenario_id": scenario_id}),
                    "corr": str(corr),
                },
            )
        return resp

    def run_batch(
        self,
        ctx: AuthorizedContext,
        *,
        run_id: UUID,
        expected_cursor: int,
        batch_size: int = 5,
        idempotency_key: str,
        scenario_id: str = "F-R01",
        lease_seconds: int = 30,
        correlation_id: UUID | None = None,
        now_provider: Callable[[], datetime] | None = None,
        faults: FaultInjector | None = None,
    ) -> dict[str, Any]:
        """Execute API-010 split-phase batch: Phase A Reserve -> Score Unlocked -> Phase B Atomic Commit."""
        if batch_size < 1 or batch_size > 5:
            raise ApiError(status_code=422, code="VALIDATION_ERROR", message="batch_size must be 1..5")
        if expected_cursor < 0:
            raise ApiError(status_code=422, code="VALIDATION_ERROR", message="expected_cursor must be >= 0")
        if not idempotency_key or len(idempotency_key) > 128:
            raise ApiError(status_code=422, code="VALIDATION_ERROR", message="Invalid Idempotency-Key")

        clock = now_provider or (lambda: datetime.now(timezone.utc))
        corr = correlation_id or uuid4()
        fault_cfg = faults or FaultInjector()
        owner_token = uuid4()
        req_digest = sha256_hex(
            canonical_json_bytes(
                {
                    "operation": "API-010",
                    "run_id": str(run_id),
                    "expected_cursor": expected_cursor,
                    "batch_size": batch_size,
                }
            )
        )

        # ---- PHASE A: Acquire lease, reserve quota, verify cursor/idempotency, then RELEASE locks ----
        ref_now = clock()
        period_start = _utc_day(ref_now)
        plan: dict[str, Any] = {}

        try:
            with self.db.tx_context(
                purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject
            ) as (conn, tracker):
                # Lock Class 1 -> Class 2 -> Class 3 -> Class 4 strictly ordered.
                tracker.acquire(LockClass.GLOBAL_QUOTA, f"advisory:run:{run_id}")
                ensure_counter(
                    conn,
                    resource="replay_events",
                    period_start=period_start,
                    scope_key="global",
                    limit_value=self.daily_global_event_limit,
                    reconciled_at=ref_now,
                )
                ensure_counter(
                    conn,
                    resource="replay_events",
                    period_start=period_start,
                    scope_key=str(ctx.scope_id),
                    limit_value=self.daily_scope_event_limit,
                    reconciled_at=ref_now,
                )

                # Check existing idempotency request BEFORE mutating cursor/lease.
                # Lock Class 3 first if we touch scope/session before Class 4.
                tracker.acquire(LockClass.PRINCIPAL_SCOPE, f"scope:{ctx.scope_id}")
                self._assert_scope_active_locked(conn, ctx.scope_id, ref_now)

                tracker.acquire(LockClass.RUN_LEASE_IDEMP, f"idemp:API-010:{idempotency_key}")
                existing = (
                    conn.execute(
                        text(
                            """
                            SELECT id, digest, status, run_id, original_cursor, source_manifest,
                                   progress, response, epoch
                              FROM fs_private.idempotency_requests
                             WHERE scope_id = :sid AND operation = 'API-010' AND key = :key
                             FOR UPDATE
                            """
                        ),
                        {"sid": str(ctx.scope_id), "key": idempotency_key},
                    )
                    .mappings()
                    .first()
                )

                if existing is not None:
                    if existing["digest"] != req_digest:
                        raise ApiError(
                            status_code=409,
                            code="IDEMPOTENCY_CONFLICT",
                            message="Same Idempotency-Key reused with different digest/cursor/batch",
                        )
                    if existing["status"] in {"COMPLETED", "PARTIAL_TERMINAL", "FAILED_TERMINAL"}:
                        self._record_attempt_metric(
                            conn,
                            scope_id=ctx.scope_id,
                            period_start=period_start,
                            resource="replay_attempts",
                            value=Decimal("1"),
                            source="api_010_idempotent_replay",
                        )
                        return dict(existing["response"])

                    # In-flight or crashed partial recovery (F-R03): lock run + lease in Class 4 order.
                    tracker.acquire(LockClass.RUN_LEASE_IDEMP, f"lease:{run_id}")
                    lease = (
                        conn.execute(
                            text(
                                """
                                SELECT epoch, owner_token, expires_at
                                  FROM fs_private.replay_leases
                                 WHERE scope_id = :sid AND replay_id = :rid
                                 FOR UPDATE
                                """
                            ),
                            {"sid": str(ctx.scope_id), "rid": str(run_id)},
                        )
                        .mappings()
                        .first()
                    )
                    if lease is not None and lease["expires_at"] > ref_now:
                        raise ApiError(
                            status_code=409,
                            code="REQUEST_IN_PROGRESS",
                            message="Original replay batch still executing under active lease",
                            retryable=True,
                            retry_after=1,
                        )

                    next_epoch = int(lease["epoch"]) + 1 if lease is not None else int(existing["epoch"]) + 1
                    manifest = dict(existing["source_manifest"] or {})
                    all_orders: list[int] = list(manifest.get("orders") or [])
                    progress_items: list[dict[str, Any]] = list(existing["progress"] or [])
                    committed_orders = {
                        int(item["source_order"])
                        for item in progress_items
                        if item.get("status") == "COMMITTED"
                    }
                    unresolved_orders = [o for o in all_orders if o not in committed_orders]

                    run_row = self._lock_run_row(conn, tracker, ctx.scope_id, run_id)
                    if run_row["state"] not in {"CREATED", "RUNNING"}:
                        raise ApiError(
                            status_code=409 if "PAUSED" in run_row["state"] else 400,
                            code="INVALID_STATE" if "PAUSED" not in run_row["state"] else run_row["state"],
                            message=f"Replay run in state {run_row['state']} cannot resume partial recovery",
                        )
                    if unresolved_orders and int(run_row["cursor"]) >= unresolved_orders[0]:
                        raise ApiError(
                            status_code=409,
                            code="CURSOR_CONFLICT",
                            message=f"Run cursor {run_row['cursor']} already past unresolved order {unresolved_orders[0]}",
                        )
                    new_exp = ref_now + timedelta(seconds=lease_seconds)
                    conn.execute(
                        text(
                            """
                            INSERT INTO fs_private.replay_leases (
                                replay_id, scope_id, epoch, owner_token, expires_at, expected_cursor
                            ) VALUES (:rid, :sid, :epoch, :tok, :exp, :ecur)
                            ON CONFLICT (replay_id) DO UPDATE
                               SET epoch = :epoch, owner_token = :tok, expires_at = :exp, expected_cursor = :ecur
                            """
                        ),
                        {
                            "rid": str(run_id),
                            "sid": str(ctx.scope_id),
                            "epoch": next_epoch,
                            "tok": str(owner_token),
                            "exp": new_exp,
                            "ecur": int(run_row["cursor"]),
                        },
                    )
                    conn.execute(
                        text(
                            """
                            UPDATE fs_private.idempotency_requests
                               SET status = 'PARTIAL_IN_PROGRESS',
                                   epoch = :epoch,
                                   updated_at = now()
                             WHERE id = :id
                            """
                        ),
                        {"id": str(existing["id"]), "epoch": next_epoch},
                    )
                    plan = {
                        "request_id": UUID(str(existing["id"])),
                        "epoch": next_epoch,
                        "bundle_id": UUID(str(run_row["bundle_id"])),
                        "prefix_items": progress_items,
                        "unresolved_orders": unresolved_orders,
                        "scenario_id": manifest.get("scenario_id", scenario_id),
                        "is_fresh": False,
                    }
                else:
                    # Fresh request: lock run and lease in canonical Class 4 ascending key order!
                    tracker.acquire(LockClass.RUN_LEASE_IDEMP, f"lease:{run_id}")
                    lease = (
                        conn.execute(
                            text(
                                """
                                SELECT epoch, owner_token, expires_at
                                  FROM fs_private.replay_leases
                                 WHERE scope_id = :sid AND replay_id = :rid
                                 FOR UPDATE
                                """
                            ),
                            {"sid": str(ctx.scope_id), "rid": str(run_id)},
                        )
                        .mappings()
                        .first()
                    )
                    if lease is not None and lease["expires_at"] > ref_now:
                        raise ApiError(
                            status_code=409,
                            code="CURSOR_CONFLICT",
                            message="Concurrent replay batch already holds active lease for this run",
                            retryable=True,
                            retry_after=1,
                        )

                    run_row = self._lock_run_row(conn, tracker, ctx.scope_id, run_id)
                    if run_row["state"] not in {"CREATED", "RUNNING"}:
                        raise ApiError(
                            status_code=409 if "PAUSED" in run_row["state"] else 400,
                            code="INVALID_STATE" if "PAUSED" not in run_row["state"] else run_row["state"],
                            message=f"Replay run in state {run_row['state']} cannot accept batch without control recovery",
                        )
                    if int(run_row["cursor"]) != expected_cursor:
                        raise ApiError(
                            status_code=409,
                            code="CURSOR_CONFLICT",
                            message=f"Expected cursor {expected_cursor} != authoritative run cursor {run_row['cursor']}",
                        )

                    next_epoch = int(lease["epoch"]) + 1 if lease is not None else 1
                    target_orders = list(range(expected_cursor + 1, expected_cursor + batch_size + 1))
                    req_id = uuid4()
                    new_exp = ref_now + timedelta(seconds=lease_seconds)

                    conn.execute(
                        text(
                            """
                            INSERT INTO fs_private.replay_leases (
                                replay_id, scope_id, epoch, owner_token, expires_at, expected_cursor
                            ) VALUES (:rid, :sid, :epoch, :tok, :exp, :ecur)
                            ON CONFLICT (replay_id) DO UPDATE
                               SET epoch = :epoch, owner_token = :tok, expires_at = :exp, expected_cursor = :ecur
                            """
                        ),
                        {
                            "rid": str(run_id),
                            "sid": str(ctx.scope_id),
                            "epoch": next_epoch,
                            "tok": str(owner_token),
                            "exp": new_exp,
                            "ecur": expected_cursor,
                        },
                    )
                    conn.execute(
                        text(
                            """
                            UPDATE fs_private.replay_runs
                               SET state = 'RUNNING', updated_at = now()
                             WHERE scope_id = :sid AND id = :rid
                            """
                        ),
                        {"sid": str(ctx.scope_id), "rid": str(run_id)},
                    )
                    conn.execute(
                        text(
                            """
                            INSERT INTO fs_private.idempotency_requests (
                                id, scope_id, operation, key, digest, status, run_id,
                                original_cursor, source_manifest, progress, epoch, expires_at
                            ) VALUES (
                                :id, :sid, 'API-010', :key, :digest, 'PROCESSING', :rid,
                                :ecur, CAST(:man AS jsonb), '[]'::jsonb, :epoch, :exp
                            )
                            """
                        ),
                        {
                            "id": str(req_id),
                            "sid": str(ctx.scope_id),
                            "key": idempotency_key,
                            "digest": req_digest,
                            "rid": str(run_id),
                            "ecur": expected_cursor,
                            "man": json.dumps({"scenario_id": scenario_id, "orders": target_orders}),
                            "epoch": next_epoch,
                            "exp": ref_now + timedelta(hours=24),
                        },
                    )
                    plan = {
                        "request_id": req_id,
                        "epoch": next_epoch,
                        "bundle_id": UUID(str(run_row["bundle_id"])),
                        "prefix_items": [],
                        "unresolved_orders": target_orders,
                        "scenario_id": scenario_id,
                        "is_fresh": True,
                    }
        except ApiError as exc:
            # Record conservative admission attempt metric for rejected 409 contenders / conflicts (TC-16).
            with self.db.tx_context(purpose="GLOBAL_SETTLEMENT", scope_id=ctx.scope_id, subject=ctx.subject) as (
                mconn,
                _,
            ):
                self._record_attempt_metric(
                    mconn,
                    scope_id=ctx.scope_id,
                    period_start=period_start,
                    resource="replay_attempts",
                    value=Decimal("1"),
                    source=f"api_010_denied_{exc.code.lower()}",
                )
            raise

        # Book separate atomic quota reservation for this request attempt (Class 1 -> Class 2).
        res_global_id: UUID
        res_scoped_id: UUID
        try:
            with self.db.tx_context(
                purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject
            ) as (conn, tracker):
                amt = Decimal(max(1, len(plan["unresolved_orders"])))
                r_glob = reserve_quota(
                    conn,
                    tracker,
                    scope_id=ctx.scope_id,
                    replay_id=run_id,
                    request_id=plan["request_id"],
                    operation="API-010",
                    resource="replay_events",
                    period_start=period_start,
                    scope_key="global",
                    amount=amt,
                    epoch=plan["epoch"],
                    now=ref_now,
                )
                r_scp = reserve_quota(
                    conn,
                    tracker,
                    scope_id=ctx.scope_id,
                    replay_id=run_id,
                    request_id=plan["request_id"],
                    operation="API-010",
                    resource="replay_events",
                    period_start=period_start,
                    scope_key=str(ctx.scope_id),
                    amount=amt,
                    epoch=plan["epoch"],
                    now=ref_now,
                )
                res_global_id = r_glob.reservation_id
                res_scoped_id = r_scp.reservation_id
        except ApiError:
            # Release freshly claimed lease/PROCESSING state if quota reservation fails closed (Sec Med-3).
            with self.db.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (cconn, _):
                cconn.execute(
                    text(
                        """
                        UPDATE fs_private.replay_leases
                           SET expires_at = LEAST(expires_at, :now)
                         WHERE scope_id = :sid AND replay_id = :rid AND epoch = :ep AND owner_token = :tok
                        """
                    ),
                    {"now": ref_now, "sid": str(ctx.scope_id), "rid": str(run_id), "ep": plan["epoch"], "tok": str(owner_token)},
                )
                if plan.get("is_fresh"):
                    cconn.execute(
                        text(
                            """
                            UPDATE fs_private.idempotency_requests
                               SET status = 'FAILED_TERMINAL',
                                   response = CAST(:resp AS jsonb),
                                   updated_at = now()
                             WHERE scope_id = :sid AND id = :req_id AND status = 'PROCESSING'
                            """
                        ),
                        {
                            "resp": json.dumps({"code": "QUOTA_DENIED", "message": "Quota reservation rejected before scoring"}),
                            "sid": str(ctx.scope_id),
                            "req_id": str(plan["request_id"]),
                        },
                    )
            raise

        # ---- OUTSIDE DB LOCKS: Model Scoring & As-Of Feature Computation ----
        if fault_cfg.on_before_scoring is not None:
            fault_cfg.on_before_scoring(plan["epoch"], owner_token)

        # Load prior committed history snapshot cleanly (no write locks held!).
        with self.db.tx_context(
            purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject
        ) as (conn, _):
            prior_rows = (
                conn.execute(
                    text(
                        """
                        SELECT e.source_entity_key AS cust_key, t.source_event_time, t.source_order, t.amount
                          FROM fs_private.transactions t
                          JOIN fs_private.entities e ON e.scope_id = t.scope_id AND e.id = t.customer_id
                         WHERE t.scope_id = :sid AND t.replay_id = :rid
                        """
                    ),
                    {"sid": str(ctx.scope_id), "rid": str(run_id)},
                )
                .mappings()
                .all()
            )
            history_pool = [
                HistoricalEvent(
                    scope_id=str(ctx.scope_id),
                    customer_id=str(r["cust_key"]),
                    event_ts=r["source_event_time"],
                    source_order=int(r["source_order"]),
                    amount=float(r["amount"]),
                    committed=True,
                )
                for r in prior_rows
            ]

        scored_candidates: list[dict[str, Any]] = []
        for order in plan["unresolved_orders"]:
            spec = self._resolve_event_spec(run_id, plan["scenario_id"], order)
            if order in fault_cfg.retryable_fault_orders:
                scored_candidates.append({"spec": spec, "retryable_fault": True})
                continue

            combined_hist = list(history_pool) + [
                HistoricalEvent(
                    scope_id=str(ctx.scope_id),
                    customer_id=spec.customer_key,
                    event_ts=h_ts,
                    source_order=h_ord,
                    amount=h_amt,
                    committed=True,
                )
                for (h_ts, h_ord, h_amt) in spec.prior_history
            ]
            try:
                if spec.extra_fields:
                    from fraudshield_features import validate_raw_features

                    validate_raw_features(
                        {"amount": spec.amount, "prior_count_24h": 0, **spec.extra_fields}
                    )
                prior_cnt = compute_prior_count_24h(
                    combined_hist,
                    scope_id=str(ctx.scope_id),
                    customer_id=spec.customer_key,
                    event_ts=spec.event_time,
                    source_order=spec.source_order,
                )
                raw_features = {"amount": spec.amount, "prior_count_24h": prior_cnt}
            except FeatureQuarantineError as exc:
                scored_candidates.append(
                    {"spec": spec, "quarantine": (exc.code, str(exc))}
                )
                continue

            # Pre-check numeric validity even if inference/hash overrides trigger below.
            dep_hash = (
                fault_cfg.deployed_hash_override
                or spec.deployed_artifact_hash
                or self.runtime._artifact_hash
                or MODEL_ARTIFACT_SHA256
            )
            inf_fault = spec.force_inference_fault or (order in fault_cfg.inference_fault_orders)

            # Call native XGBoost runtime cleanly with slots=1 preview, re-evaluated under DB capacity lock in Phase B.
            # Notice if V06 invalid, runtime returns INVALID cleanly regardless of slots!
            preview_res: ServingResult = self.runtime.score_features(
                raw_features,
                review_slots_available=1,
                deployed_artifact_hash=dep_hash,
                inference_fault=inf_fault,
            )
            scored_candidates.append(
                {
                    "spec": spec,
                    "prior_count": prior_cnt,
                    "raw_features": raw_features,
                    "preview_result": preview_res,
                    "dep_hash": dep_hash,
                    "inf_fault": inf_fault,
                }
            )
            if preview_res.status in {STATUS_SCORED, STATUS_UNSCORED}:
                history_pool.append(
                    HistoricalEvent(
                        scope_id=str(ctx.scope_id),
                        customer_id=spec.customer_key,
                        event_ts=spec.event_time,
                        source_order=spec.source_order,
                        amount=float(spec.amount),
                        committed=True,
                    )
                )

        # ---- PHASE B: Per-event atomic commit under exact §36 lock order + fencing ----
        items_out: list[dict[str, Any]] = list(plan["prefix_items"])
        halted_partial = False
        batch_status = "COMPLETED"
        retry_directive = "NONE"
        blocked_reason: str | None = None
        events_processed_attempt = 0
        settled_flag = {"done": False}

        try:
            for idx, cand in enumerate(scored_candidates):
                spec: SourceEventSpec = cand["spec"]

                if halted_partial:
                    items_out.append(
                        {
                            "source_order": spec.source_order,
                            "event_id": spec.source_tx_id,
                            "status": "NOT_ATTEMPTED",
                        }
                    )
                    continue

                events_processed_attempt += 1

                if cand.get("retryable_fault"):
                    halted_partial = True
                    batch_status = "PARTIAL_TERMINAL"
                    retry_directive = "NEW_SUFFIX_KEY"
                    blocked_reason = "TRANSIENT_DOWNSTREAM_FAULT"
                    items_out.append(
                        {
                            "source_order": spec.source_order,
                            "event_id": spec.source_tx_id,
                            "status": "RETRYABLE",
                            "error_code": "TRANSIENT_FAULT",
                        }
                    )
                    continue

                # Commit one event atomically inside its own durable transaction!
                def _commit_one(_attempt: int) -> dict[str, Any]:
                    commit_now = clock()
                    with self.db.tx_context(
                        purpose="SCOPED_API",
                        scope_id=ctx.scope_id,
                        subject=ctx.subject,
                        isolation_level="REPEATABLE READ",
                    ) as (conn, tracker):
                        tracker.acquire(LockClass.PRINCIPAL_SCOPE, f"scope:{ctx.scope_id}")
                        self._assert_scope_active_locked(conn, ctx.scope_id, commit_now)

                        tracker.acquire(LockClass.RUN_LEASE_IDEMP, f"idemp:API-010:{idempotency_key}")
                        idemp_epoch = conn.execute(
                            text(
                                """
                                SELECT epoch FROM fs_private.idempotency_requests
                                 WHERE scope_id = :sid AND id = :req_id
                                 FOR UPDATE
                                """
                            ),
                            {"sid": str(ctx.scope_id), "req_id": str(plan["request_id"])},
                        ).scalar_one_or_none()
                        if idemp_epoch is None or int(idemp_epoch) != plan["epoch"]:
                            raise ApiError(
                                status_code=409,
                                code="LEASE_EXPIRED",
                                message="Idempotency epoch superseded before event commit",
                            )
                        tracker.acquire(LockClass.RUN_LEASE_IDEMP, f"lease:{run_id}")
                        lease = (
                            conn.execute(
                                text(
                                    """
                                    SELECT epoch, owner_token, expires_at
                                      FROM fs_private.replay_leases
                                     WHERE scope_id = :sid AND replay_id = :rid
                                     FOR UPDATE
                                    """
                                ),
                                {"sid": str(ctx.scope_id), "rid": str(run_id)},
                            )
                            .mappings()
                            .first()
                        )
                        if (
                            lease is None
                            or int(lease["epoch"]) != plan["epoch"]
                            or str(lease["owner_token"]) != str(owner_token)
                            or lease["expires_at"] <= commit_now
                        ):
                            raise ApiError(
                                status_code=409,
                                code="LEASE_EXPIRED",
                                message="Stale worker epoch or expired replay lease blocked commit",
                            )

                        run_row = self._lock_run_row(conn, tracker, ctx.scope_id, run_id)

                        # Handle invalid/quarantined event (V06) cleanly: no tx/decision rows!
                        if "quarantine" in cand or (
                            "preview_result" in cand and cand["preview_result"].status == "INVALID"
                        ):
                            q_code, q_msg = cand.get("quarantine") or (
                                cand["preview_result"].quarantine_code or "INVALID_INPUT",
                                cand["preview_result"].reason,
                            )
                            dlq_id = uuid4()
                            evt_digest = sha256_hex(
                                canonical_json_bytes({"tx": spec.source_tx_id, "order": spec.source_order})
                            )
                            conn.execute(
                                text(
                                    """
                                    INSERT INTO fs_private.dead_letters (
                                        id, scope_id, replay_id, source_order, original_event_id,
                                        failure_code, digest, attempts, redacted_ref, state
                                    ) VALUES (
                                        :id, :sid, :rid, :ord, :orig_eid, :fcode, :dig, 1, :rref, 'OPEN'
                                    )
                                    """
                                ),
                                {
                                    "id": str(dlq_id),
                                    "sid": str(ctx.scope_id),
                                    "rid": str(run_id),
                                    "ord": spec.source_order,
                                    "orig_eid": str(uuid4()),
                                    "fcode": q_code,
                                    "dig": evt_digest,
                                    "rref": f"quarantine:order={spec.source_order}:{q_msg[:80]}",
                                },
                            )
                            conn.execute(
                                text(
                                    """
                                    UPDATE fs_private.replay_runs
                                       SET state = 'PAUSED_UNAVAILABLE', version = version + 1, updated_at = now()
                                     WHERE scope_id = :sid AND id = :rid
                                    """
                                ),
                                {"sid": str(ctx.scope_id), "rid": str(run_id)},
                            )
                            return {
                                "kind": "HALT_PARTIAL",
                                "batch_status": "PARTIAL_TERMINAL",
                                "retry_directive": "STOP",
                                "blocked_reason": q_code,
                                "item": {
                                    "source_order": spec.source_order,
                                    "event_id": spec.source_tx_id,
                                    "status": "QUARANTINED",
                                    "error_code": q_code,
                                },
                            }

                        preview: ServingResult = cand["preview_result"]
                        if preview.status == STATUS_PAUSED_UNAVAILABLE:
                            conn.execute(
                                text(
                                    """
                                    UPDATE fs_private.replay_runs
                                       SET state = 'PAUSED_UNAVAILABLE', version = version + 1, updated_at = now()
                                     WHERE scope_id = :sid AND id = :rid
                                    """
                                ),
                                {"sid": str(ctx.scope_id), "rid": str(run_id)},
                            )
                            return {
                                "kind": "HALT_PARTIAL",
                                "batch_status": "PARTIAL_TERMINAL",
                                "retry_directive": "STOP",
                                "blocked_reason": "DEPLOYMENT_MISMATCH",
                                "item": {
                                    "source_order": spec.source_order,
                                    "event_id": spec.source_tx_id,
                                    "status": STATUS_PAUSED_UNAVAILABLE,
                                    "error_code": "DEPLOYMENT_MISMATCH",
                                },
                            }

                        # Re-check capacity strictly under §36 Lock Class 5!
                        interval_start = _utc_interval_hour(spec.event_time)
                        tracker.acquire(
                            LockClass.CAPACITY_APPROVAL,
                            f"review_cap:{run_id}:{interval_start.isoformat()}",
                        )
                        cap_row = (
                            conn.execute(
                                text(
                                    """
                                    SELECT capacity, extension, used, reserved, version
                                      FROM fs_private.review_capacity
                                     WHERE scope_id = :sid AND run_id = :rid AND interval_start = :istart
                                     FOR UPDATE
                                    """
                                ),
                                {
                                    "sid": str(ctx.scope_id),
                                    "rid": str(run_id),
                                    "istart": interval_start,
                                },
                            )
                            .mappings()
                            .first()
                        )
                        if cap_row is None:
                            conn.execute(
                                text(
                                    """
                                    INSERT INTO fs_private.review_capacity (
                                        scope_id, run_id, interval_start, capacity, extension, used, reserved, version
                                    ) VALUES (:sid, :rid, :istart, 5, 0, 0, 0, 1)
                                    """
                                ),
                                {"sid": str(ctx.scope_id), "rid": str(run_id), "istart": interval_start},
                            )
                            cap_row = {"capacity": 5, "extension": 0, "used": 0, "reserved": 0}

                        admission_avail = max(
                            0,
                            int(cap_row["capacity"]) + int(cap_row["extension"]) - int(cap_row["used"]) - int(cap_row["reserved"]),
                        )
                        active_avail = max(
                            0,
                            int(run_row["active_review_limit"])
                            - int(run_row["active_review_count"])
                            - int(run_row["active_review_reserved"]),
                        )
                        effective_slots = min(admission_avail, active_avail)

                        final_res = self.runtime.score_features(
                            cand["raw_features"],
                            review_slots_available=effective_slots,
                            deployed_artifact_hash=cand["dep_hash"],
                            inference_fault=cand["inf_fault"],
                        )

                        if final_res.status == STATUS_PAUSED_CAPACITY:
                            conn.execute(
                                text(
                                    """
                                    UPDATE fs_private.replay_runs
                                       SET state = 'PAUSED_CAPACITY', version = version + 1, updated_at = now()
                                     WHERE scope_id = :sid AND id = :rid
                                    """
                                ),
                                {"sid": str(ctx.scope_id), "rid": str(run_id)},
                            )
                            tracker.acquire(
                                LockClass.BUSINESS_AUDIT_OUTBOX, f"audit:pause:{spec.source_order}"
                            )
                            conn.execute(
                                text(
                                    """
                                    INSERT INTO fs_private.audit_logs (
                                        id, scope_id, actor_id, action, target_type, target_id, before_after, correlation_id
                                    ) VALUES (
                                        :id, :sid, :actor, 'REPLAY_PAUSED_CAPACITY', 'REPLAY_RUN', :rid, CAST(:ba AS jsonb), :corr
                                    )
                                    """
                                ),
                                {
                                    "id": str(uuid4()),
                                    "sid": str(ctx.scope_id),
                                    "actor": str(ctx.subject),
                                    "rid": str(run_id),
                                    "ba": json.dumps({"blocked_order": spec.source_order}),
                                    "corr": str(corr),
                                },
                            )
                            return {
                                "kind": "HALT_PARTIAL",
                                "batch_status": "PARTIAL_TERMINAL",
                                "retry_directive": "STOP",
                                "blocked_reason": "PAUSED_CAPACITY",
                                "item": {
                                    "source_order": spec.source_order,
                                    "event_id": spec.source_tx_id,
                                    "status": STATUS_PAUSED_CAPACITY,
                                    "error_code": "PAUSED_CAPACITY",
                                },
                            }

                        # Class 6: Entities & Feature State
                        cust_id = self._ensure_customer_entity(
                            conn, ctx.scope_id, spec.customer_key
                        )
                        tracker.acquire(
                            LockClass.FEATURE_KEY,
                            f"feature_state:{ctx.scope_id}:{run_id}:{cust_id}:24h",
                        )
                        conn.execute(
                            text(
                                """
                                INSERT INTO fs_private.feature_state (
                                    scope_id, replay_id, entity_id, window_code, manifest_id, state, last_order, version
                                ) VALUES (
                                    :sid, :rid, :eid, '24h', :fmid, CAST(:st AS jsonb), :ord, 1
                                )
                                ON CONFLICT (scope_id, replay_id, entity_id, window_code) DO UPDATE
                                   SET state = CAST(:st AS jsonb),
                                       last_order = GREATEST(fs_private.feature_state.last_order, :ord),
                                       version = fs_private.feature_state.version + 1
                                """
                            ),
                            {
                                "sid": str(ctx.scope_id),
                                "rid": str(run_id),
                                "eid": str(cust_id),
                                "fmid": str(DEFAULT_FEATURE_MANIFEST_UUID),
                                "st": json.dumps(cand["raw_features"]),
                                "ord": spec.source_order,
                            },
                        )

                        # Class 7: Business targets, snapshot, decision, alert, outbox, audit
                        tracker.acquire(
                            LockClass.BUSINESS_AUDIT_OUTBOX, f"tx:{spec.source_order}:{spec.source_tx_id}"
                        )
                        tx_id = uuid4()
                        dec_id = uuid4()
                        snap_id = uuid4() if final_res.status == STATUS_SCORED else None
                        tx_payload_hash = sha256_hex(
                            canonical_json_bytes(
                                {
                                    "source_tx_id": spec.source_tx_id,
                                    "source_order": spec.source_order,
                                    "amount": str(spec.amount),
                                }
                            )
                        )
                        conn.execute(
                            text(
                                """
                                INSERT INTO fs_private.transactions (
                                    id, scope_id, replay_id, dataset_version_id, source_tx_id,
                                    source_order, source_event_time, amount, unit, customer_id, payload_hash
                                ) VALUES (
                                    :tid, :sid, :rid, :dvid, :stxid, :ord, :etime, :amt, :unit, :cid, :phash
                                )
                                """
                            ),
                            {
                                "tid": str(tx_id),
                                "sid": str(ctx.scope_id),
                                "rid": str(run_id),
                                "dvid": str(DEFAULT_DATASET_VERSION_UUID),
                                "stxid": spec.source_tx_id,
                                "ord": spec.source_order,
                                "etime": spec.event_time,
                                "amt": Decimal(str(spec.amount)),
                                "unit": spec.unit,
                                "cid": str(cust_id),
                                "phash": tx_payload_hash,
                            },
                        )

                        if snap_id is not None:
                            feat_hash = sha256_hex(canonical_json_bytes(cand["raw_features"]))
                            conn.execute(
                                text(
                                    """
                                    INSERT INTO fs_private.feature_snapshots (
                                        id, scope_id, transaction_id, manifest_id, feature_hash, values, as_of
                                    ) VALUES (
                                        :snid, :sid, :tid, :fmid, :fhash, CAST(:vals AS jsonb), :asof
                                    )
                                    """
                                ),
                                {
                                    "snid": str(snap_id),
                                    "sid": str(ctx.scope_id),
                                    "tid": str(tx_id),
                                    "fmid": str(DEFAULT_FEATURE_MANIFEST_UUID),
                                    "fhash": feat_hash,
                                    "vals": json.dumps(cand["raw_features"]),
                                    "asof": spec.event_time,
                                },
                            )

                        conn.execute(
                            text(
                                """
                                INSERT INTO fs_private.decisions (
                                    id, scope_id, transaction_id, snapshot_id, bundle_id,
                                    status, p, anomaly, action, risk_band, reason_codes, decision_at
                                ) VALUES (
                                    :did, :sid, :tid, :snid, :bid,
                                    :status, :p, NULL, :action, :band, CAST(:reasons AS jsonb), :d_at
                                )
                                """
                            ),
                            {
                                "did": str(dec_id),
                                "sid": str(ctx.scope_id),
                                "tid": str(tx_id),
                                "snid": str(snap_id) if snap_id is not None else None,
                                "bid": str(plan["bundle_id"]),
                                "status": final_res.status,
                                "p": final_res.probability if final_res.status == STATUS_SCORED else None,
                                "action": final_res.action,
                                "band": final_res.risk_band if final_res.status == STATUS_SCORED else None,
                                "reasons": json.dumps([final_res.reason]),
                                "d_at": commit_now,
                            },
                        )

                        if final_res.action == ACTION_REVIEW:
                            conn.execute(
                                text(
                                    """
                                    UPDATE fs_private.review_capacity
                                       SET used = used + 1, version = version + 1
                                     WHERE scope_id = :sid AND run_id = :rid AND interval_start = :istart
                                    """
                                ),
                                {"sid": str(ctx.scope_id), "rid": str(run_id), "istart": interval_start},
                            )
                            conn.execute(
                                text(
                                    """
                                    UPDATE fs_private.replay_runs
                                       SET active_review_count = active_review_count + 1
                                     WHERE scope_id = :sid AND id = :rid
                                    """
                                ),
                                {"sid": str(ctx.scope_id), "rid": str(run_id)},
                            )
                            conn.execute(
                                text(
                                    """
                                    INSERT INTO fs_private.review_slots (
                                        id, scope_id, run_id, interval_start, decision_id,
                                        state, admission_consumed, active_generation
                                    ) VALUES (
                                        :slid, :sid, :rid, :istart, :did, 'CONSUMED', true, 1
                                    )
                                    """
                                ),
                                {
                                    "slid": str(uuid4()),
                                    "sid": str(ctx.scope_id),
                                    "rid": str(run_id),
                                    "istart": interval_start,
                                    "did": str(dec_id),
                                },
                            )

                        alert_id: UUID | None = None
                        if final_res.status == STATUS_UNSCORED or final_res.action in {"REVIEW", "DECLINE"}:
                            alert_id = uuid4()
                            sev = (
                                final_res.risk_band
                                if final_res.risk_band in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
                                else "HIGH"
                            )
                            conn.execute(
                                text(
                                    """
                                    INSERT INTO fs_private.alerts (
                                        id, scope_id, decision_id, severity, priority, state, due_at
                                    ) VALUES (
                                        :aid, :sid, :did, :sev, 80.0, 'NEW', :due
                                    )
                                    """
                                ),
                                {
                                    "aid": str(alert_id),
                                    "sid": str(ctx.scope_id),
                                    "did": str(dec_id),
                                    "sev": sev,
                                    "due": commit_now + timedelta(minutes=15),
                                },
                            )

                        evt_id = uuid4()
                        envelope = {
                            "event_id": str(evt_id),
                            "event_type": "decision.created.v1",
                            "schema_version": "1.0",
                            "scope_id": str(ctx.scope_id),
                            "correlation_id": str(corr),
                            "payload": {
                                "run_id": str(run_id),
                                "source_order": spec.source_order,
                                "transaction_id": str(tx_id),
                                "decision_id": str(dec_id),
                                "action": final_res.action,
                                "status": final_res.status,
                                "alert_id": str(alert_id) if alert_id else None,
                            },
                        }
                        env_hash = sha256_hex(canonical_json_bytes(envelope["payload"]))
                        conn.execute(
                            text(
                                """
                                INSERT INTO fs_private.events_outbox (
                                    event_id, scope_id, event_type, aggregate_id, envelope, payload_hash, status
                                ) VALUES (
                                    :eid, :sid, 'decision.created.v1', :agg, CAST(:env AS jsonb), :phash, 'PENDING'
                                )
                                """
                            ),
                            {
                                "eid": str(evt_id),
                                "sid": str(ctx.scope_id),
                                "agg": str(dec_id),
                                "env": json.dumps(envelope),
                                "phash": env_hash,
                            },
                        )

                        conn.execute(
                            text(
                                """
                                INSERT INTO fs_private.audit_logs (
                                    id, scope_id, actor_id, action, target_type, target_id, before_after, correlation_id
                                ) VALUES (
                                    :id, :sid, :actor, 'EVENT_DECISION_COMMITTED', 'DECISION', :did, CAST(:ba AS jsonb), :corr
                                )
                                """
                            ),
                            {
                                "id": str(uuid4()),
                                "sid": str(ctx.scope_id),
                                "actor": str(ctx.subject),
                                "did": str(dec_id),
                                "ba": json.dumps(
                                    {"source_order": spec.source_order, "action": final_res.action, "status": final_res.status}
                                ),
                                "corr": str(corr),
                            },
                        )

                        item_entry = {
                            "source_order": spec.source_order,
                            "event_id": spec.source_tx_id,
                            "status": "COMMITTED",
                            "decision_status": final_res.status,
                            "action": final_res.action,
                            "risk_band": final_res.risk_band,
                            "probability": final_res.probability,
                            "transaction_id": str(tx_id),
                            "decision_id": str(dec_id),
                            "alert_id": str(alert_id) if alert_id else None,
                            "outbox_event_id": str(evt_id),
                        }

                        conn.execute(
                            text(
                                """
                                UPDATE fs_private.replay_runs
                                   SET cursor = :ord,
                                       simulation_clock = GREATEST(simulation_clock, :etime),
                                       version = version + 1,
                                       updated_at = now()
                                 WHERE scope_id = :sid AND id = :rid
                                """
                            ),
                            {
                                "ord": spec.source_order,
                                "etime": spec.event_time,
                                "sid": str(ctx.scope_id),
                                "rid": str(run_id),
                            },
                        )
                        conn.execute(
                            text(
                                """
                                UPDATE fs_private.idempotency_requests
                                   SET status = 'PARTIAL_IN_PROGRESS',
                                       progress = progress || CAST(:entry AS jsonb),
                                       updated_at = now()
                                 WHERE scope_id = :sid AND id = :req_id
                                """
                            ),
                            {
                                "sid": str(ctx.scope_id),
                                "req_id": str(plan["request_id"]),
                                "entry": json.dumps([item_entry]),
                            },
                        )
                        return {"kind": "COMMITTED", "item": item_entry}

                outcome, _ = self.db.run_with_serialization_retry(_commit_one)
                items_out.append(outcome["item"])
                if outcome["kind"] == "HALT_PARTIAL":
                    halted_partial = True
                    batch_status = outcome["batch_status"]
                    retry_directive = outcome["retry_directive"]
                    blocked_reason = outcome["blocked_reason"]
                elif fault_cfg.crash_after_order is not None and spec.source_order == fault_cfg.crash_after_order:
                    # F-R03: crash after durable prefix commit before remaining orders & terminal response!
                    raise _PreCommitCrash(f"Simulated crash after order {spec.source_order} durable commit")

            # ---- FINALIZE TERMINAL RESPONSE & SETTLE QUOTA ----
            fin_now = clock()
            with self.db.tx_context(
                purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject
            ) as (conn, tracker):
                settle_reservation(
                    conn,
                    tracker,
                    reservation_id=res_global_id,
                    actual_consumed=Decimal(max(1, events_processed_attempt)),
                    observation_revision=1,
                    source="api_010_batch",
                    correlation_id=corr,
                )
                settle_reservation(
                    conn,
                    tracker,
                    reservation_id=res_scoped_id,
                    actual_consumed=Decimal(max(1, events_processed_attempt)),
                    observation_revision=1,
                    source="api_010_batch",
                    correlation_id=corr,
                )

                tracker.acquire(LockClass.RUN_LEASE_IDEMP, f"idemp:API-010:{idempotency_key}")
                fin_idemp_epoch = conn.execute(
                    text(
                        """
                        SELECT epoch FROM fs_private.idempotency_requests
                         WHERE scope_id = :sid AND id = :req_id
                         FOR UPDATE
                        """
                    ),
                    {"sid": str(ctx.scope_id), "req_id": str(plan["request_id"])},
                ).scalar_one_or_none()
                tracker.acquire(LockClass.RUN_LEASE_IDEMP, f"lease:{run_id}")
                fin_lease = (
                    conn.execute(
                        text(
                            """
                            SELECT epoch, owner_token
                              FROM fs_private.replay_leases
                             WHERE scope_id = :sid AND replay_id = :rid
                             FOR UPDATE
                            """
                        ),
                        {"sid": str(ctx.scope_id), "rid": str(run_id)},
                    )
                    .mappings()
                    .first()
                )
                if (
                    fin_lease is None
                    or int(fin_lease["epoch"]) != plan["epoch"]
                    or str(fin_lease["owner_token"]) != str(owner_token)
                    or fin_idemp_epoch is None
                    or int(fin_idemp_epoch) != plan["epoch"]
                ):
                    raise ApiError(
                        status_code=409,
                        code="LEASE_EXPIRED",
                        message="Stale worker lease cannot finalize idempotency request",
                    )
                run_after = self._lock_run_row(conn, tracker, ctx.scope_id, run_id)
                committed_cursor = int(run_after["cursor"])

                # Release lease expiration cleanly while preserving monotonic epoch.
                conn.execute(
                    text(
                        """
                        UPDATE fs_private.replay_leases
                           SET expires_at = LEAST(expires_at, :fin_now),
                               expected_cursor = :cur
                         WHERE scope_id = :sid AND replay_id = :rid AND epoch = :ep
                        """
                    ),
                    {
                        "fin_now": fin_now,
                        "cur": committed_cursor,
                        "sid": str(ctx.scope_id),
                        "rid": str(run_id),
                        "ep": plan["epoch"],
                    },
                )

                response_body = {
                    "run_id": str(run_id),
                    "request_id": str(plan["request_id"]),
                    "batch_status": batch_status,
                    "retry_directive": retry_directive,
                    "blocked_reason": blocked_reason,
                    "items": items_out,
                    "committed_cursor": committed_cursor,
                    "next_cursor": committed_cursor,
                    "lease_epoch": plan["epoch"],
                    "mode": "DEMO" if ctx.scope_kind == "DEMO" else "LOCAL",
                }
                conn.execute(
                    text(
                        """
                        UPDATE fs_private.idempotency_requests
                           SET status = :st,
                               progress = CAST(:prog AS jsonb),
                               response = CAST(:resp AS jsonb),
                               updated_at = now()
                         WHERE scope_id = :sid AND id = :req_id AND epoch = :ep
                        """
                    ),
                    {
                        "st": "COMPLETED" if batch_status == "COMPLETED" else "PARTIAL_TERMINAL",
                        "prog": json.dumps(items_out),
                        "resp": json.dumps(response_body),
                        "sid": str(ctx.scope_id),
                        "req_id": str(plan["request_id"]),
                        "ep": plan["epoch"],
                    },
                )
                self.notifications.publish_if_eligible(
                    conn,
                    envelope=NotificationEnvelope(
                        scope_id=ctx.scope_id,
                        resource_type="REPLAY_RUN",
                        resource_id=run_id,
                        version=int(run_after["version"]),
                        event_kind="REPLAY_BATCH_FINALIZED",
                        emitted_at=fin_now,
                    ),
                    now=fin_now,
                )

            settled_flag["done"] = True
            if fault_cfg.drop_response_after_commit:
                raise ApiError(
                    status_code=503,
                    code="RESPONSE_DELIVERY_LOST",
                    message="Simulated network drop after durable terminal commit; retry SAME_ORIGINAL_KEY",
                    retryable=True,
                )
            return response_body

        except _PreCommitCrash as exc:
            # Settle conservative attempt debit on crash without finalizing idempotency_requests!
            with self.db.tx_context(purpose="GLOBAL_SETTLEMENT", subject=ctx.subject) as (conn, tracker):
                settle_reservation(
                    conn,
                    tracker,
                    reservation_id=res_global_id,
                    actual_consumed=Decimal(max(1, events_processed_attempt)),
                    observation_revision=1,
                    source="api_010_crash_attempt",
                    correlation_id=corr,
                )
                settle_reservation(
                    conn,
                    tracker,
                    reservation_id=res_scoped_id,
                    actual_consumed=Decimal(max(1, events_processed_attempt)),
                    observation_revision=1,
                    source="api_010_crash_attempt",
                    correlation_id=corr,
                )
            raise ApiError(
                status_code=503,
                code="WORKER_CRASHED",
                message=str(exc),
                retryable=True,
            ) from exc

        except ApiError:
            if settled_flag["done"]:
                raise
            with self.db.tx_context(purpose="GLOBAL_SETTLEMENT", subject=ctx.subject) as (conn, tracker):
                settle_reservation(
                    conn,
                    tracker,
                    reservation_id=res_global_id,
                    actual_consumed=Decimal(max(1, events_processed_attempt)),
                    observation_revision=1,
                    source="api_010_aborted_attempt",
                    correlation_id=corr,
                )
                settle_reservation(
                    conn,
                    tracker,
                    reservation_id=res_scoped_id,
                    actual_consumed=Decimal(max(1, events_processed_attempt)),
                    observation_revision=1,
                    source="api_010_aborted_attempt",
                    correlation_id=corr,
                )
            raise
        except Exception:
            if not settled_flag["done"]:
                with self.db.tx_context(purpose="GLOBAL_SETTLEMENT", subject=ctx.subject) as (conn, tracker):
                    settle_reservation(
                        conn,
                        tracker,
                        reservation_id=res_global_id,
                        actual_consumed=Decimal(max(1, events_processed_attempt)),
                        observation_revision=1,
                        source="api_010_unexpected_error",
                        correlation_id=corr,
                    )
                    settle_reservation(
                        conn,
                        tracker,
                        reservation_id=res_scoped_id,
                        actual_consumed=Decimal(max(1, events_processed_attempt)),
                        observation_revision=1,
                        source="api_010_unexpected_error",
                        correlation_id=corr,
                    )
            raise

    def replay_control(
        self,
        ctx: AuthorizedContext,
        *,
        run_id: UUID,
        action: str,
        expected_version: int,
        idempotency_key: str,
        interval_start: datetime | None = None,
        extension: int | None = None,
        command_id: UUID | None = None,
        target_hash: str | None = None,
        result: str | None = None,
        reason: str | None = None,
        checker_context: AuthorizedContext | None = None,
        use_sandbox_checker: bool = False,
        correlation_id: UUID | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Execute API-008 control actions including CapacityCommand request/approve/atomic server apply."""
        if action == "APPLY_CAPACITY_EXTENSION":
            raise ApiError(
                status_code=403,
                code="FORBIDDEN",
                message="APPLY_CAPACITY_EXTENSION is an internal server-only action",
            )
        if action not in {
            "PAUSE",
            "RESUME",
            "STOP",
            "RESET",
            "RESOLVE_QUARANTINE",
            "REQUEST_CAPACITY_EXTENSION",
            "APPROVE_CAPACITY_EXTENSION",
        }:
            raise ApiError(status_code=422, code="VALIDATION_ERROR", message=f"Unsupported API-008 action: {action}")

        ref_now = now or datetime.now(timezone.utc)
        corr = correlation_id or uuid4()

        if action in {"PAUSE", "RESUME", "STOP"}:
            ctrl_digest = sha256_hex(
                canonical_json_bytes(
                    {"operation": "API-008", "action": action, "run_id": str(run_id), "expected_version": expected_version}
                )
            )
            with self.db.tx_context(
                purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject
            ) as (conn, tracker):
                tracker.acquire(LockClass.PRINCIPAL_SCOPE, f"scope:{ctx.scope_id}")
                self._assert_scope_active_locked(conn, ctx.scope_id, ref_now)
                tracker.acquire(LockClass.RUN_LEASE_IDEMP, f"idemp:API-008:{idempotency_key}")
                existing_ctrl = (
                    conn.execute(
                        text(
                            """
                            SELECT digest, response FROM fs_private.idempotency_requests
                             WHERE scope_id = :sid AND operation = 'API-008' AND key = :key
                             FOR UPDATE
                            """
                        ),
                        {"sid": str(ctx.scope_id), "key": idempotency_key},
                    )
                    .mappings()
                    .first()
                )
                if existing_ctrl is not None:
                    if existing_ctrl["digest"] != ctrl_digest:
                        raise ApiError(status_code=409, code="IDEMPOTENCY_CONFLICT", message="API-008 Idempotency-Key conflict")
                    if existing_ctrl["response"] is not None:
                        return dict(existing_ctrl["response"])

                run_row = self._lock_run_row(conn, tracker, ctx.scope_id, run_id)
                cur_state = str(run_row["state"])
                allowed_prev = {
                    "PAUSE": {"CREATED", "RUNNING"},
                    "RESUME": {"PAUSED"},
                    "STOP": {"CREATED", "RUNNING", "PAUSED", "PAUSED_CAPACITY", "PAUSED_UNAVAILABLE"},
                }[action]
                if cur_state not in allowed_prev:
                    raise ApiError(
                        status_code=409,
                        code="INVALID_STATE",
                        message=f"Cannot execute {action} when run state is {cur_state}",
                    )
                if int(run_row["version"]) != expected_version:
                    raise ApiError(status_code=409, code="VERSION_CONFLICT", message="Stale replay expected_version")
                new_state = {"PAUSE": "PAUSED", "RESUME": "RUNNING", "STOP": "STOPPED"}[action]
                updated = (
                    conn.execute(
                        text(
                            """
                            UPDATE fs_private.replay_runs
                               SET state = :st, version = version + 1, updated_at = now()
                             WHERE scope_id = :sid AND id = :rid
                            RETURNING id, state, cursor, version
                            """
                        ),
                        {"st": new_state, "sid": str(ctx.scope_id), "rid": str(run_id)},
                    )
                    .mappings()
                    .one()
                )
                resp = {
                    "run_id": str(updated["id"]),
                    "state": updated["state"],
                    "cursor": int(updated["cursor"]),
                    "version": int(updated["version"]),
                }
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.idempotency_requests (
                            id, scope_id, operation, key, digest, status, run_id,
                            progress, response, epoch, expires_at
                        ) VALUES (
                            :id, :sid, 'API-008', :key, :dig, 'COMPLETED', :rid,
                            '[]'::jsonb, CAST(:resp AS jsonb), 1, :exp
                        )
                        """
                    ),
                    {
                        "id": str(uuid4()),
                        "sid": str(ctx.scope_id),
                        "key": idempotency_key,
                        "dig": ctrl_digest,
                        "rid": str(run_id),
                        "resp": json.dumps(resp),
                        "exp": ref_now + timedelta(hours=24),
                    },
                )
                return resp

        if action == "REQUEST_CAPACITY_EXTENSION":
            if "capacity.request" not in ctx.permissions:
                raise ApiError(status_code=403, code="FORBIDDEN", message="Missing capacity.request permission")
            if interval_start is None or extension is None or isinstance(extension, bool) or not (1 <= extension <= 20):
                raise ApiError(
                    status_code=422,
                    code="VALIDATION_ERROR",
                    message="interval_start and extension (1..20) required",
                )
            norm_interval = (
                interval_start.replace(tzinfo=timezone.utc)
                if interval_start.tzinfo is None
                else interval_start.astimezone(timezone.utc)
            )
            cmd_payload = {
                "scope_id": str(ctx.scope_id),
                "run_id": str(run_id),
                "interval_start": norm_interval.isoformat(),
                "extension": extension,
                "expected_version": expected_version,
                "reason": reason or "Authorized capacity extension request",
                "maker": str(ctx.subject),
            }
            cmd_hash = sha256_hex(canonical_json_bytes(cmd_payload))
            with self.db.tx_context(
                purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject
            ) as (conn, tracker):
                tracker.acquire(LockClass.PRINCIPAL_SCOPE, f"scope:{ctx.scope_id}")
                self._assert_scope_active_locked(conn, ctx.scope_id, ref_now)
                tracker.acquire(LockClass.RUN_LEASE_IDEMP, f"idemp:API-008-CAP-REQ:{idempotency_key}")
                existing_req = (
                    conn.execute(
                        text(
                            """
                            SELECT digest, response FROM fs_private.idempotency_requests
                             WHERE scope_id = :sid AND operation = 'API-008-CAP-REQ' AND key = :key
                             FOR UPDATE
                            """
                        ),
                        {"sid": str(ctx.scope_id), "key": idempotency_key},
                    )
                    .mappings()
                    .first()
                )
                if existing_req is not None:
                    if existing_req["digest"] != cmd_hash:
                        raise ApiError(status_code=409, code="IDEMPOTENCY_CONFLICT", message="Capacity request Idempotency-Key conflict")
                    if existing_req["response"] is not None:
                        return dict(existing_req["response"])

                run_row = self._lock_run_row(conn, tracker, ctx.scope_id, run_id)
                tracker.acquire(
                    LockClass.CAPACITY_APPROVAL,
                    f"review_cap:{run_id}:{norm_interval.isoformat()}",
                )
                cap = (
                    conn.execute(
                        text(
                            """
                            SELECT extension, version FROM fs_private.review_capacity
                             WHERE scope_id = :sid AND run_id = :rid AND interval_start = :istart
                             FOR UPDATE
                            """
                        ),
                        {"sid": str(ctx.scope_id), "rid": str(run_id), "istart": norm_interval},
                    )
                    .mappings()
                    .first()
                )
                if cap is None:
                    raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Capacity interval not found")
                if int(cap["version"]) != expected_version:
                    raise ApiError(status_code=409, code="VERSION_CONFLICT", message="Stale capacity expected_version")
                if int(cap["extension"]) + extension > 20:
                    raise ApiError(
                        status_code=429,
                        code="CAPACITY_EXHAUSTED",
                        message="Cumulative capacity extension exceeds maximum 20 per interval",
                    )

                req_id = uuid4()
                resp = {
                    "command_id": str(req_id),
                    "run_id": str(run_id),
                    "target_hash": cmd_hash,
                    "status": "PENDING_APPROVAL",
                    "expected_version": expected_version,
                    "extension": extension,
                }
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.idempotency_requests (
                            id, scope_id, operation, key, digest, status, run_id,
                            progress, response, epoch, expires_at
                        ) VALUES (
                            :id, :sid, 'API-008-CAP-REQ', :key, :dig, 'COMPLETED', :rid,
                            CAST(:prog AS jsonb), CAST(:resp AS jsonb), 1, :exp
                        )
                        """
                    ),
                    {
                        "id": str(req_id),
                        "sid": str(ctx.scope_id),
                        "key": idempotency_key,
                        "dig": cmd_hash,
                        "rid": str(run_id),
                        "prog": json.dumps(cmd_payload),
                        "resp": json.dumps(resp),
                        "exp": ref_now + timedelta(hours=24),
                    },
                )
                return resp

        if action == "APPROVE_CAPACITY_EXTENSION":
            if command_id is None or target_hash is None or result not in {"APPROVED", "REJECTED"}:
                raise ApiError(
                    status_code=422,
                    code="VALIDATION_ERROR",
                    message="command_id, target_hash, and result (APPROVED/REJECTED) required",
                )
            # Determine actual checker actor (cannot be plain D/F user without capacity.approve or scoped sandbox).
            acting_ctx = checker_context or ctx
            if use_sandbox_checker:
                if ctx.role_code != "D" or ctx.sandbox_checker_id is None:
                    raise ApiError(
                        status_code=403,
                        code="FORBIDDEN",
                        message="Scripted sandbox checker valid only for active DEMO scope",
                    )
                checker_actor = ctx.sandbox_checker_id
                simulated_flag = True
            else:
                if "capacity.approve" not in acting_ctx.permissions:
                    raise ApiError(
                        status_code=403,
                        code="FORBIDDEN",
                        message="replay.control alone cannot approve capacity; requires capacity.approve",
                    )
                checker_actor = acting_ctx.subject
                simulated_flag = False

            with self.db.tx_context(
                purpose="SCOPED_API", scope_id=ctx.scope_id, subject=acting_ctx.subject
            ) as (conn, tracker):
                tracker.acquire(LockClass.PRINCIPAL_SCOPE, f"scope:{ctx.scope_id}")
                self._assert_scope_active_locked(conn, ctx.scope_id, ref_now)
                tracker.acquire(LockClass.RUN_LEASE_IDEMP, f"cmd:{command_id}")
                cmd_row = (
                    conn.execute(
                        text(
                            """
                            SELECT id, digest, progress
                              FROM fs_private.idempotency_requests
                             WHERE scope_id = :sid AND id = :cid AND operation = 'API-008-CAP-REQ'
                             FOR UPDATE
                            """
                        ),
                        {"sid": str(ctx.scope_id), "cid": str(command_id)},
                    )
                    .mappings()
                    .first()
                )
                if cmd_row is None:
                    raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Capacity command not found")
                if cmd_row["digest"] != target_hash:
                    raise ApiError(status_code=409, code="TARGET_HASH_MISMATCH", message="Capacity command target_hash mismatch")

                run_row = self._lock_run_row(conn, tracker, ctx.scope_id, run_id)

                cmd_data = dict(cmd_row["progress"])
                if UUID(str(cmd_data["run_id"])) != run_id:
                    raise ApiError(
                        status_code=404,
                        code="NOT_FOUND_OR_SCOPE",
                        message="Capacity command belongs to a different replay run",
                    )
                istart = datetime.fromisoformat(cmd_data["interval_start"])
                ext_amt = int(cmd_data["extension"])
                maker_id = UUID(cmd_data["maker"])

                tracker.acquire(LockClass.CAPACITY_APPROVAL, f"review_cap:{run_id}:{istart.isoformat()}")
                cap = (
                    conn.execute(
                        text(
                            """
                            SELECT capacity, extension, used, reserved, version
                              FROM fs_private.review_capacity
                             WHERE scope_id = :sid AND run_id = :rid AND interval_start = :istart
                             FOR UPDATE
                            """
                        ),
                        {"sid": str(ctx.scope_id), "rid": str(run_id), "istart": istart},
                    )
                    .mappings()
                    .first()
                )
                if cap is None:
                    raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Capacity row missing")

                # Duplicate approval replay check.
                already_app = (
                    conn.execute(
                        text(
                            """
                            SELECT id, result, capacity_applied_at
                              FROM fs_private.approvals
                             WHERE scope_id = :sid AND capacity_command_id = :cid AND result = 'APPROVED'
                             FOR UPDATE
                            """
                        ),
                        {"sid": str(ctx.scope_id), "cid": str(command_id)},
                    )
                    .mappings()
                    .first()
                )
                if already_app is not None:
                    raise ApiError(
                        status_code=409,
                        code="VERSION_CONFLICT",
                        message="Capacity command approval already applied atomically (no second increment)",
                    )

                if int(cap["version"]) != expected_version:
                    raise ApiError(status_code=409, code="VERSION_CONFLICT", message="Stale capacity version at approval")
                if int(cap["extension"]) + ext_amt > 20:
                    raise ApiError(
                        status_code=429,
                        code="CAPACITY_EXHAUSTED",
                        message="Cumulative extension exceeds 20 cap",
                    )
                if maker_id == checker_actor:
                    raise ApiError(status_code=403, code="FORBIDDEN", message="Maker cannot approve own capacity request")

                app_id = uuid4()
                applied_at = ref_now if result == "APPROVED" else None
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.approvals (
                            id, scope_id, target_type, capacity_run_id, capacity_interval_start,
                            capacity_extension, capacity_applied_at, capacity_command_id,
                            target_hash, target_revision, simulated, maker, checker, result, reason
                        ) VALUES (
                            :aid, :sid, 'CAPACITY', :rid, :istart, :ext, :app_at, :cid,
                            :thash, :trev, :sim, :maker, :checker, :res, :reason
                        )
                        """
                    ),
                    {
                        "aid": str(app_id),
                        "sid": str(ctx.scope_id),
                        "rid": str(run_id),
                        "istart": istart,
                        "ext": ext_amt,
                        "app_at": applied_at,
                        "cid": str(command_id),
                        "thash": target_hash,
                        "trev": expected_version,
                        "sim": simulated_flag,
                        "maker": str(maker_id),
                        "checker": str(checker_actor),
                        "res": result,
                        "reason": reason or f"Capacity {result}",
                    },
                )
                new_ext = int(cap["extension"])
                new_ver = int(cap["version"])
                if result == "APPROVED":
                    updated_cap = (
                        conn.execute(
                            text(
                                """
                                UPDATE fs_private.review_capacity
                                   SET extension = extension + :ext, version = version + 1
                                 WHERE scope_id = :sid AND run_id = :rid AND interval_start = :istart
                                RETURNING extension, version
                                """
                            ),
                            {"ext": ext_amt, "sid": str(ctx.scope_id), "rid": str(run_id), "istart": istart},
                        )
                        .mappings()
                        .one()
                    )
                    new_ext = int(updated_cap["extension"])
                    new_ver = int(updated_cap["version"])

                tracker.acquire(LockClass.BUSINESS_AUDIT_OUTBOX, f"audit:cap:{app_id}")
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.audit_logs (
                            id, scope_id, actor_id, action, target_type, target_id, before_after, correlation_id
                        ) VALUES (
                            :id, :sid, :actor, 'CAPACITY_COMMAND_APPLIED', 'CAPACITY', :cid, CAST(:ba AS jsonb), :corr
                        )
                        """
                    ),
                    {
                        "id": str(uuid4()),
                        "sid": str(ctx.scope_id),
                        "actor": str(checker_actor),
                        "cid": str(command_id),
                        "ba": json.dumps({"extension": new_ext, "result": result, "clock_unchanged": True}),
                        "corr": str(corr),
                    },
                )
                return {
                    "approval_id": str(app_id),
                    "command_id": str(command_id),
                    "result": result,
                    "extension": new_ext,
                    "capacity_version": new_ver,
                    "simulation_clock": run_row["simulation_clock"].isoformat(),
                }

        if action == "RESOLVE_QUARANTINE":
            with self.db.tx_context(
                purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject
            ) as (conn, tracker):
                tracker.acquire(LockClass.PRINCIPAL_SCOPE, f"scope:{ctx.scope_id}")
                self._assert_scope_active_locked(conn, ctx.scope_id, ref_now)
                run_row = self._lock_run_row(conn, tracker, ctx.scope_id, run_id)
                if int(run_row["version"]) != expected_version:
                    raise ApiError(status_code=409, code="VERSION_CONFLICT", message="Stale replay expected_version")
                if run_row["state"] != "PAUSED_UNAVAILABLE":
                    raise ApiError(status_code=409, code="INVALID_STATE", message="Run is not PAUSED_UNAVAILABLE")
                updated = (
                    conn.execute(
                        text(
                            """
                            UPDATE fs_private.replay_runs
                               SET state = 'RUNNING', version = version + 1, updated_at = now()
                             WHERE scope_id = :sid AND id = :rid
                            RETURNING id, state, cursor, version
                            """
                        ),
                        {"sid": str(ctx.scope_id), "rid": str(run_id)},
                    )
                    .mappings()
                    .one()
                )
                tracker.acquire(LockClass.BUSINESS_AUDIT_OUTBOX, f"audit:quar:{run_id}")
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.audit_logs (
                            id, scope_id, actor_id, action, target_type, target_id, before_after, correlation_id
                        ) VALUES (
                            :id, :sid, :actor, 'REPLAY_QUARANTINE_RESOLVED', 'REPLAY_RUN', :rid, CAST(:ba AS jsonb), :corr
                        )
                        """
                    ),
                    {
                        "id": str(uuid4()),
                        "sid": str(ctx.scope_id),
                        "actor": str(ctx.subject),
                        "rid": str(run_id),
                        "ba": json.dumps({"from": "PAUSED_UNAVAILABLE", "to": "RUNNING", "reason": reason or "Cleared"}),
                        "corr": str(corr),
                    },
                )
                return {
                    "run_id": str(updated["id"]),
                    "state": updated["state"],
                    "cursor": int(updated["cursor"]),
                    "version": int(updated["version"]),
                }

        if action == "RESET":
            with self.db.tx_context(
                purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject
            ) as (conn, tracker):
                tracker.acquire(LockClass.PRINCIPAL_SCOPE, f"scope:{ctx.scope_id}")
                self._assert_scope_active_locked(conn, ctx.scope_id, ref_now)
                run_row = self._lock_run_row(conn, tracker, ctx.scope_id, run_id)
                if int(run_row["version"]) != expected_version:
                    raise ApiError(status_code=409, code="VERSION_CONFLICT", message="Stale replay expected_version")
                conn.execute(
                    text(
                        """
                        UPDATE fs_private.replay_runs
                           SET state = 'STOPPED', version = version + 1, updated_at = now()
                         WHERE scope_id = :sid AND id = :rid
                        """
                    ),
                    {"sid": str(ctx.scope_id), "rid": str(run_id)},
                )
                new_run_id = uuid4()
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.replay_runs (
                            id, scope_id, session_id, dataset_version_id, bundle_id,
                            state, cursor, simulation_clock, active_review_limit, speed
                        ) VALUES (
                            :new_rid, :sid, :sess_id, :dvid, :bid,
                            'CREATED', 0, :sim_clock, :limit, 1.00
                        )
                        """
                    ),
                    {
                        "new_rid": str(new_run_id),
                        "sid": str(ctx.scope_id),
                        "sess_id": str(ctx.session_id) if ctx.session_id else None,
                        "dvid": str(DEFAULT_DATASET_VERSION_UUID),
                        "bid": str(run_row["bundle_id"]),
                        "sim_clock": DEFAULT_BASE_TIME,
                        "limit": int(run_row["active_review_limit"]),
                    },
                )
                reset_interval = _utc_interval_hour(DEFAULT_BASE_TIME)
                tracker.acquire(
                    LockClass.CAPACITY_APPROVAL,
                    f"review_cap:{new_run_id}:{reset_interval.isoformat()}",
                )
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.review_capacity (
                            scope_id, run_id, interval_start, capacity, extension, used, reserved
                        ) VALUES (:sid, :new_rid, :istart, :cap, 0, 0, 0)
                        """
                    ),
                    {
                        "sid": str(ctx.scope_id),
                        "new_rid": str(new_run_id),
                        "istart": reset_interval,
                        "cap": int(run_row["active_review_limit"]),
                    },
                )
                return {
                    "previous_run_id": str(run_id),
                    "run_id": str(new_run_id),
                    "state": "CREATED",
                    "cursor": 0,
                    "version": 1,
                }

        raise ApiError(status_code=422, code="VALIDATION_ERROR", message=f"Action {action} requires explicit params")

    def close_case_release_slot(
        self,
        ctx: AuthorizedContext,
        *,
        run_id: UUID,
        decision_id: UUID,
        checker_ctx: AuthorizedContext | None = None,
        use_sandbox_checker: bool = False,
        disposition: str = "LEGITIMATE",
        reason: str = "Verified review closed",
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Open & close a case for a REVIEW decision, releasing ONLY active slot (admission non-refundable)."""
        if disposition not in {"FRAUD", "LEGITIMATE", "INCONCLUSIVE"}:
            raise ApiError(status_code=422, code="VALIDATION_ERROR", message="Invalid disposition")
        ref_now = now or datetime.now(timezone.utc)
        acting_checker = checker_ctx.subject if checker_ctx else (ctx.sandbox_checker_id if use_sandbox_checker else None)
        if acting_checker is None or acting_checker == ctx.subject:
            raise ApiError(status_code=403, code="FORBIDDEN", message="Distinct checker required to close case")

        with self.db.tx_context(
            purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject
        ) as (conn, tracker):
            tracker.acquire(LockClass.PRINCIPAL_SCOPE, f"scope:{ctx.scope_id}")
            self._assert_scope_active_locked(conn, ctx.scope_id, ref_now)
            run_row = self._lock_run_row(conn, tracker, ctx.scope_id, run_id)

            tracker.acquire(LockClass.CAPACITY_APPROVAL, f"slot:{decision_id}")
            slot = (
                conn.execute(
                    text(
                        """
                        SELECT id, interval_start, state
                          FROM fs_private.review_slots
                         WHERE scope_id = :sid AND decision_id = :did
                         FOR UPDATE
                        """
                    ),
                    {"sid": str(ctx.scope_id), "did": str(decision_id)},
                )
                .mappings()
                .first()
            )
            if slot is None:
                raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Review slot for decision not found")
            if slot["state"] == "RELEASED":
                return {"released": False, "active_review_count": int(run_row["active_review_count"])}

            alert_id = conn.execute(
                text("SELECT id FROM fs_private.alerts WHERE scope_id = :sid AND decision_id = :did"),
                {"sid": str(ctx.scope_id), "did": str(decision_id)},
            ).scalar_one()

            case_id = uuid4()
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.cases (
                        id, scope_id, alert_id, assignee_id, state, current_revision, closed_at
                    ) VALUES (:cid, :sid, :aid, :maker, 'CLOSED', 1, :c_at)
                    """
                ),
                {"cid": str(case_id), "sid": str(ctx.scope_id), "aid": str(alert_id), "maker": str(ctx.subject), "c_at": ref_now},
            )
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.case_revisions (
                        case_id, revision_no, scope_id, maker, checker,
                        proposed_disposition, final_disposition, submitted_hash, reason, submitted_at, approved_at
                    ) VALUES (
                        :cid, 1, :sid, :maker, :checker, :disp, :disp, :shash, :reason, :ts, :ts
                    )
                    """
                ),
                {
                    "cid": str(case_id),
                    "sid": str(ctx.scope_id),
                    "maker": str(ctx.subject),
                    "checker": str(acting_checker),
                    "disp": disposition,
                    "shash": sha256_hex(canonical_json_bytes({"case_id": str(case_id), "disp": disposition})),
                    "reason": reason,
                    "ts": ref_now,
                },
            )

            conn.execute(
                text(
                    """
                    UPDATE fs_private.review_slots
                       SET state = 'RELEASED', released_at = :ts
                     WHERE scope_id = :sid AND id = :slid
                    """
                ),
                {"ts": ref_now, "sid": str(ctx.scope_id), "slid": str(slot["id"])},
            )
            updated_run = (
                conn.execute(
                    text(
                        """
                        UPDATE fs_private.replay_runs
                           SET active_review_count = GREATEST(0, active_review_count - 1),
                               state = CASE WHEN state = 'PAUSED_CAPACITY' THEN 'RUNNING' ELSE state END,
                               version = version + 1
                         WHERE scope_id = :sid AND id = :rid
                        RETURNING active_review_count, state
                        """
                    ),
                    {"sid": str(ctx.scope_id), "rid": str(run_id)},
                )
                .mappings()
                .one()
            )
            return {
                "case_id": str(case_id),
                "released": True,
                "active_review_count": int(updated_run["active_review_count"]),
                "run_state": updated_run["state"],
            }

    def drain_outbox_to_inbox(
        self,
        ctx: AuthorizedContext,
        *,
        consumer_code: str = "alert_enrichment_consumer",
        origin_namespace: str = "local",
        max_events: int = 5,
        simulate_duplicate_delivery: bool = False,
    ) -> dict[str, int]:
        """Deliver bounded outbox messages to idempotent events_inbox (TC-15, TC-19)."""
        if max_events < 1 or max_events > 25:
            raise ApiError(status_code=422, code="VALIDATION_ERROR", message="max_events out of bounds")
        delivered = 0
        duplicates_absorbed = 0

        with self.db.tx_context(
            purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject
        ) as (conn, tracker):
            tracker.acquire(LockClass.PRINCIPAL_SCOPE, f"scope:{ctx.scope_id}")
            tracker.acquire(LockClass.BUSINESS_AUDIT_OUTBOX, f"outbox_drain:{consumer_code}")
            rows = (
                conn.execute(
                    text(
                        """
                        SELECT event_id, payload_hash, envelope, status
                          FROM fs_private.events_outbox
                         WHERE scope_id = :sid
                           AND (:dup = true OR status IN ('PENDING', 'PROCESSING'))
                         ORDER BY created_at, event_id
                         LIMIT :lim
                         FOR UPDATE
                        """
                    ),
                    {"sid": str(ctx.scope_id), "dup": simulate_duplicate_delivery, "lim": max_events},
                )
                .mappings()
                .all()
            )

            for r in rows:
                eid = r["event_id"]
                existing = (
                    conn.execute(
                        text(
                            """
                            SELECT payload_hash
                              FROM fs_private.events_inbox
                             WHERE scope_id = :sid AND consumer_code = :cc
                               AND origin_namespace = :orig AND event_id = :eid
                            """
                        ),
                        {"sid": str(ctx.scope_id), "cc": consumer_code, "orig": origin_namespace, "eid": str(eid)},
                    )
                    .mappings()
                    .first()
                )
                if existing is not None:
                    if existing["payload_hash"] == r["payload_hash"]:
                        duplicates_absorbed += 1
                    else:
                        conn.execute(
                            text(
                                """
                                INSERT INTO fs_private.dead_letters (
                                    id, scope_id, original_event_id, failure_code, digest, attempts, redacted_ref, state
                                ) VALUES (
                                    :id, :sid, :oeid, 'INBOX_HASH_CONFLICT', :dig, 1, 'inbox:conflict', 'OPEN'
                                )
                                """
                            ),
                            {"id": str(uuid4()), "sid": str(ctx.scope_id), "oeid": str(eid), "dig": r["payload_hash"]},
                        )
                    continue

                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.events_inbox (
                            scope_id, consumer_code, origin_namespace, event_id,
                            local_outbox_id, payload_hash, envelope, effect_ref
                        ) VALUES (
                            :sid, :cc, :orig, :eid, :loid, :phash, CAST(:env AS jsonb), :eff
                        )
                        """
                    ),
                    {
                        "sid": str(ctx.scope_id),
                        "cc": consumer_code,
                        "orig": origin_namespace,
                        "eid": str(eid),
                        "loid": str(eid) if origin_namespace == "local" else None,
                        "phash": r["payload_hash"],
                        "env": json.dumps(r["envelope"]),
                        "eff": str(uuid4()),
                    },
                )
                conn.execute(
                    text(
                        """
                        UPDATE fs_private.events_outbox
                           SET status = 'DISPATCHED', attempts = attempts + 1
                         WHERE scope_id = :sid AND event_id = :eid
                        """
                    ),
                    {"sid": str(ctx.scope_id), "eid": str(eid)},
                )
                delivered += 1

        return {"delivered": delivered, "duplicates_absorbed": duplicates_absorbed}

    def list_events_cursor(
        self,
        ctx: AuthorizedContext,
        *,
        run_id: UUID,
        since_cursor: int = 0,
        limit: int = 25,
        as_polling: bool = False,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Execute API-011 / HTTP cursor resync with strict scope check & optional >=5s poll guard."""
        if limit < 1 or limit > 100:
            raise ApiError(status_code=422, code="VALIDATION_ERROR", message="limit must be 1..100")
        if as_polling:
            self.notifications.check_polling_cadence(scope_id=ctx.scope_id, subject=ctx.subject, now=now)

        with self.db.tx_context(
            purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject
        ) as (conn, _):
            run = (
                conn.execute(
                    text("SELECT id, cursor, state FROM fs_private.replay_runs WHERE scope_id = :sid AND id = :rid"),
                    {"sid": str(ctx.scope_id), "rid": str(run_id)},
                )
                .mappings()
                .first()
            )
            if run is None:
                raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Replay run not found in scope")

            rows = (
                conn.execute(
                    text(
                        """
                        SELECT t.source_order, t.source_tx_id, t.id AS transaction_id, t.amount, t.unit,
                               d.id AS decision_id, d.status, d.p, d.action, d.risk_band
                          FROM fs_private.transactions t
                          JOIN fs_private.decisions d ON d.scope_id = t.scope_id AND d.transaction_id = t.id
                         WHERE t.scope_id = :sid AND t.replay_id = :rid AND t.source_order > :cur
                         ORDER BY t.source_order ASC
                         LIMIT :lim
                        """
                    ),
                    {"sid": str(ctx.scope_id), "rid": str(run_id), "cur": since_cursor, "lim": limit},
                )
                .mappings()
                .all()
            )
            items = [
                {
                    "source_order": int(r["source_order"]),
                    "source_tx_id": r["source_tx_id"],
                    "transaction_id": str(r["transaction_id"]),
                    "amount": str(r["amount"]),
                    "unit": r["unit"],
                    "decision_id": str(r["decision_id"]),
                    "status": r["status"],
                    "probability": r["p"],
                    "action": r["action"],
                    "risk_band": r["risk_band"],
                }
                for r in rows
            ]
            last_cur = items[-1]["source_order"] if items else since_cursor
            return {
                "run_id": str(run_id),
                "run_state": run["state"],
                "authoritative_cursor": int(run["cursor"]),
                "next_cursor": last_cur,
                "items": items,
            }

    def reconcile_ledger(self, ctx: AuthorizedContext, *, run_id: UUID) -> dict[str, Any]:
        """IS-14 read-only reconciliation comparing independent committed rows vs audit/outbox/inbox."""
        with self.db.tx_context(
            purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject
        ) as (conn, _):
            tx_cnt = conn.execute(
                text("SELECT count(*) FROM fs_private.transactions WHERE scope_id = :sid AND replay_id = :rid"),
                {"sid": str(ctx.scope_id), "rid": str(run_id)},
            ).scalar_one()
            dec_cnt = conn.execute(
                text(
                    """
                    SELECT count(*) FROM fs_private.decisions d
                      JOIN fs_private.transactions t ON t.scope_id = d.scope_id AND t.id = d.transaction_id
                     WHERE d.scope_id = :sid AND t.replay_id = :rid
                    """
                ),
                {"sid": str(ctx.scope_id), "rid": str(run_id)},
            ).scalar_one()
            snap_cnt = conn.execute(
                text(
                    """
                    SELECT count(*) FROM fs_private.feature_snapshots fs
                      JOIN fs_private.transactions t ON t.scope_id = fs.scope_id AND t.id = fs.transaction_id
                     WHERE fs.scope_id = :sid AND t.replay_id = :rid
                    """
                ),
                {"sid": str(ctx.scope_id), "rid": str(run_id)},
            ).scalar_one()
            alert_cnt = conn.execute(
                text(
                    """
                    SELECT count(*) FROM fs_private.alerts a
                      JOIN fs_private.decisions d ON d.scope_id = a.scope_id AND d.id = a.decision_id
                      JOIN fs_private.transactions t ON t.scope_id = d.scope_id AND t.id = d.transaction_id
                     WHERE a.scope_id = :sid AND t.replay_id = :rid
                    """
                ),
                {"sid": str(ctx.scope_id), "rid": str(run_id)},
            ).scalar_one()
            outbox_cnt = conn.execute(
                text(
                    """
                    SELECT count(*) FROM fs_private.events_outbox
                     WHERE scope_id = :sid
                       AND event_type = 'decision.created.v1'
                       AND envelope->'payload'->>'run_id' = :rid
                    """
                ),
                {"sid": str(ctx.scope_id), "rid": str(run_id)},
            ).scalar_one()
            inbox_cnt = conn.execute(
                text(
                    """
                    SELECT count(*) FROM fs_private.events_inbox
                     WHERE scope_id = :sid
                       AND envelope->'payload'->>'run_id' = :rid
                    """
                ),
                {"sid": str(ctx.scope_id), "rid": str(run_id)},
            ).scalar_one()
            audit_cnt = conn.execute(
                text(
                    """
                    SELECT count(*) FROM fs_private.audit_logs al
                      JOIN fs_private.decisions d ON d.scope_id = al.scope_id AND d.id = al.target_id
                      JOIN fs_private.transactions t ON t.scope_id = d.scope_id AND t.id = d.transaction_id
                     WHERE al.scope_id = :sid
                       AND al.action = 'EVENT_DECISION_COMMITTED'
                       AND t.replay_id = :rid
                    """
                ),
                {"sid": str(ctx.scope_id), "rid": str(run_id)},
            ).scalar_one()
            return {
                "transactions": int(tx_cnt),
                "decisions": int(dec_cnt),
                "feature_snapshots": int(snap_cnt),
                "alerts": int(alert_cnt),
                "events_outbox": int(outbox_cnt),
                "events_inbox": int(inbox_cnt),
                "audit_committed": int(audit_cnt),
                "balanced": int(tx_cnt) == int(dec_cnt) == int(audit_cnt),
            }

    def _assert_scope_active_locked(self, conn: Connection, scope_id: UUID, ref_now: datetime) -> None:
        row = (
            conn.execute(
                text(
                    """
                    SELECT s.state AS scope_state, s.expires_at AS scope_exp,
                           ds.state AS sess_state, ds.expires_at AS sess_exp
                      FROM fs_private.scopes s
                      LEFT JOIN fs_private.demo_sessions ds ON ds.scope_id = s.id
                     WHERE s.id = :sid
                     FOR UPDATE OF s
                    """
                ),
                {"sid": str(scope_id)},
            )
            .mappings()
            .first()
        )
        if row is None or row["scope_state"] != "ACTIVE" or (
            row["scope_exp"] is not None and row["scope_exp"] <= ref_now
        ):
            raise ApiError(status_code=410, code="SESSION_EXPIRED", message="Scope inactive or expired")
        if row["sess_state"] is not None and (
            row["sess_state"] != "ACTIVE" or row["sess_exp"] <= ref_now
        ):
            raise ApiError(status_code=410, code="SESSION_EXPIRED", message="Demo session inactive or expired")

    def _lock_run_row(
        self, conn: Connection, tracker: LockOrderTracker, scope_id: UUID, run_id: UUID
    ) -> dict[str, Any]:
        tracker.acquire(LockClass.RUN_LEASE_IDEMP, f"run:{run_id}")
        row = (
            conn.execute(
                text(
                    """
                    SELECT id, scope_id, bundle_id, state, cursor, simulation_clock,
                           active_review_limit, active_review_count, active_review_reserved, version
                      FROM fs_private.replay_runs
                     WHERE scope_id = :sid AND id = :rid
                     FOR UPDATE
                    """
                ),
                {"sid": str(scope_id), "rid": str(run_id)},
            )
            .mappings()
            .first()
        )
        if row is None:
            raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Replay run not found in scope")
        return dict(row)

    def _ensure_customer_entity(self, conn: Connection, scope_id: UUID, customer_key: str) -> UUID:
        existing = conn.execute(
            text(
                """
                SELECT id FROM fs_private.entities
                 WHERE scope_id = :sid AND dataset_version_id = :dvid
                   AND kind = 'CUSTOMER' AND source_entity_key = :ckey
                """
            ),
            {"sid": str(scope_id), "dvid": str(DEFAULT_DATASET_VERSION_UUID), "ckey": customer_key},
        ).scalar_one_or_none()
        if existing is not None:
            return UUID(str(existing))
        eid = uuid4()
        conn.execute(
            text(
                """
                INSERT INTO fs_private.entities (
                    id, scope_id, dataset_version_id, source_entity_key, kind
                ) VALUES (:eid, :sid, :dvid, :ckey, 'CUSTOMER')
                ON CONFLICT (scope_id, dataset_version_id, kind, source_entity_key) DO NOTHING
                """
            ),
            {
                "eid": str(eid),
                "sid": str(scope_id),
                "dvid": str(DEFAULT_DATASET_VERSION_UUID),
                "ckey": customer_key,
            },
        )
        resolved = conn.execute(
            text(
                """
                SELECT id FROM fs_private.entities
                 WHERE scope_id = :sid AND dataset_version_id = :dvid
                   AND kind = 'CUSTOMER' AND source_entity_key = :ckey
                """
            ),
            {"sid": str(scope_id), "dvid": str(DEFAULT_DATASET_VERSION_UUID), "ckey": customer_key},
        ).scalar_one()
        return UUID(str(resolved))

    def _record_attempt_metric(
        self,
        conn: Connection,
        *,
        scope_id: UUID | None,
        period_start: datetime,
        resource: str,
        value: Decimal,
        source: str,
    ) -> None:
        conn.execute(
            text(
                """
                INSERT INTO fs_private.usage_metrics (
                    id, scope_id, resource, interval_start, value, unit, source
                ) VALUES (
                    :id, :sid, :res, :istart, :val, 'attempts', :src
                )
                """
            ),
            {
                "id": str(uuid4()),
                "sid": str(scope_id) if scope_id is not None else None,
                "res": resource,
                "istart": period_start,
                "val": value,
                "src": source,
            },
        )

    def get_session(self, ctx: AuthorizedContext, *, now: datetime | None = None) -> dict[str, Any]:
        """Execute API-006 scoped session read."""
        ref_now = now or datetime.now(timezone.utc)
        with self.db.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            row = (
                conn.execute(
                    text(
                        """
                        SELECT s.id AS scope_id, s.kind AS scope_kind, s.state AS scope_state,
                               s.expires_at AS scope_expires_at,
                               ds.id AS session_id, ds.state AS session_state, ds.expires_at AS session_expires_at,
                               ds.version AS session_version
                          FROM fs_private.scopes s
                          LEFT JOIN fs_private.demo_sessions ds ON ds.scope_id = s.id
                         WHERE s.id = :sid
                        """
                    ),
                    {"sid": str(ctx.scope_id)},
                )
                .mappings()
                .first()
            )
            if row is None:
                raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Scope not found")
            if row["scope_state"] != "ACTIVE" or (
                row["scope_expires_at"] is not None and row["scope_expires_at"] <= ref_now
            ):
                raise ApiError(status_code=410, code="SESSION_EXPIRED", message="Session expired or terminated")

            active_run = (
                conn.execute(
                    text(
                        """
                        SELECT id, state, cursor, active_review_limit, active_review_count, version
                          FROM fs_private.replay_runs
                         WHERE scope_id = :sid
                         ORDER BY created_at DESC
                         LIMIT 1
                        """
                    ),
                    {"sid": str(ctx.scope_id)},
                )
                .mappings()
                .first()
            )
            return {
                "id": str(row["session_id"] or row["scope_id"]),
                "scope_id": str(row["scope_id"]),
                "scope_kind": row["scope_kind"],
                "state": row["session_state"] or row["scope_state"],
                "expires_at": (row["session_expires_at"] or row["scope_expires_at"]).isoformat()
                if (row["session_expires_at"] or row["scope_expires_at"]) is not None
                else None,
                "version": int(row["session_version"] or 1),
                "active_run": {
                    "id": str(active_run["id"]),
                    "state": active_run["state"],
                    "cursor": int(active_run["cursor"]),
                    "active_review_limit": int(active_run["active_review_limit"]),
                    "active_review_count": int(active_run["active_review_count"]),
                    "version": int(active_run["version"]),
                }
                if active_run is not None
                else None,
            }

    def get_replay_status(self, ctx: AuthorizedContext, *, run_id: UUID) -> dict[str, Any]:
        """Execute API-012 authoritative replay run status query."""
        with self.db.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            row = (
                conn.execute(
                    text(
                        """
                        SELECT r.id, r.scope_id, r.bundle_id, r.state, r.cursor, r.simulation_clock,
                               r.active_review_limit, r.active_review_count, r.active_review_reserved,
                               r.speed, r.version, l.epoch AS lease_epoch, l.expires_at AS lease_expires_at
                          FROM fs_private.replay_runs r
                          LEFT JOIN fs_private.replay_leases l
                            ON l.scope_id = r.scope_id AND l.replay_id = r.id
                         WHERE r.scope_id = :sid AND r.id = :rid
                        """
                    ),
                    {"sid": str(ctx.scope_id), "rid": str(run_id)},
                )
                .mappings()
                .first()
            )
            if row is None:
                raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Replay run not found in scope")
            return {
                "run_id": str(row["id"]),
                "scope_id": str(row["scope_id"]),
                "bundle_id": str(row["bundle_id"]),
                "state": row["state"],
                "cursor": int(row["cursor"]),
                "simulation_clock": row["simulation_clock"].isoformat(),
                "active_review_limit": int(row["active_review_limit"]),
                "active_review_count": int(row["active_review_count"]),
                "active_review_reserved": int(row["active_review_reserved"]),
                "speed": float(row["speed"]),
                "version": int(row["version"]),
                "lease_epoch": int(row["lease_epoch"]) if row["lease_epoch"] is not None else 0,
                "lease_expires_at": row["lease_expires_at"].isoformat() if row["lease_expires_at"] else None,
            }

    def get_transaction_detail(self, ctx: AuthorizedContext, *, tx_id: UUID) -> dict[str, Any]:
        """Execute API-014 scoped transaction, decision, feature snapshot, and alert detail query."""
        with self.db.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            row = (
                conn.execute(
                    text(
                        """
                        SELECT t.id AS tx_id, t.replay_id, t.source_tx_id, t.source_order,
                               t.source_event_time, t.amount, t.unit, t.payload_hash,
                               d.id AS decision_id, d.status AS decision_status, d.action,
                               d.p AS prob, d.risk_band, d.reason_codes,
                               fs.id AS snapshot_id, fs.feature_hash, fs.values AS feature_values, fs.as_of,
                               a.id AS alert_id, a.state AS alert_state, a.severity AS alert_severity,
                               rs.id AS review_slot_id, rs.state AS review_slot_state
                          FROM fs_private.transactions t
                          LEFT JOIN fs_private.decisions d
                            ON d.scope_id = t.scope_id AND d.transaction_id = t.id
                          LEFT JOIN fs_private.feature_snapshots fs
                            ON fs.scope_id = t.scope_id AND fs.id = d.snapshot_id
                          LEFT JOIN fs_private.alerts a
                            ON a.scope_id = t.scope_id AND a.decision_id = d.id
                          LEFT JOIN fs_private.review_slots rs
                            ON rs.scope_id = t.scope_id AND rs.decision_id = d.id
                         WHERE t.scope_id = :sid AND t.id = :tid
                        """
                    ),
                    {"sid": str(ctx.scope_id), "tid": str(tx_id)},
                )
                .mappings()
                .first()
            )
            if row is None:
                raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Transaction not found in scope")
            return {
                "transaction": {
                    "id": str(row["tx_id"]),
                    "replay_id": str(row["replay_id"]),
                    "source_tx_id": row["source_tx_id"],
                    "source_order": int(row["source_order"]),
                    "source_event_time": row["source_event_time"].isoformat(),
                    "amount": float(row["amount"]),
                    "unit": row["unit"],
                    "payload_hash": row["payload_hash"],
                },
                "decision": {
                    "id": str(row["decision_id"]),
                    "status": row["decision_status"],
                    "action": row["action"],
                    "probability": float(row["prob"]) if row["prob"] is not None else None,
                    "risk_band": row["risk_band"],
                    "reason_codes": list(row["reason_codes"] or []),
                    
                }
                if row["decision_id"] is not None
                else None,
                "feature_snapshot": {
                    "id": str(row["snapshot_id"]),
                    "feature_hash": row["feature_hash"],
                    "values": dict(row["feature_values"] or {}),
                    "as_of": row["as_of"].isoformat(),
                }
                if row["snapshot_id"] is not None
                else None,
                "alert": {
                    "id": str(row["alert_id"]),
                    "state": row["alert_state"],
                    "severity": row["alert_severity"],
                }
                if row["alert_id"] is not None
                else None,
                "review_slot": {
                    "id": str(row["review_slot_id"]),
                    "state": row["review_slot_state"],
                }
                if row["review_slot_id"] is not None
                else None,
            }

    def create_case_for_decision(
        self,
        ctx: AuthorizedContext,
        *,
        decision_id: UUID,
        proposed_disposition: str = "FRAUD",
        reason: str = "Analyst review submission",
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Execute API-036 opening case & pending revision 1 for checker approval (IS-07)."""
        if proposed_disposition not in {"FRAUD", "LEGITIMATE", "INCONCLUSIVE"}:
            raise ApiError(status_code=422, code="VALIDATION_ERROR", message="Invalid proposed_disposition")
        if not reason or len(reason) < 3:
            raise ApiError(status_code=422, code="VALIDATION_ERROR", message="Case reason required")

        ref_now = now or datetime.now(timezone.utc)
        corr = uuid4()
        with self.db.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, tracker):
            tracker.acquire(LockClass.PRINCIPAL_SCOPE, f"scope:{ctx.scope_id}")
            self._assert_scope_active_locked(conn, ctx.scope_id, ref_now)

            tracker.acquire(LockClass.CAPACITY_APPROVAL, f"case_create:{decision_id}")
            alert = (
                conn.execute(
                    text(
                        """
                        SELECT a.id AS alert_id, a.state AS alert_state
                          FROM fs_private.alerts a
                         WHERE a.scope_id = :sid AND a.decision_id = :did
                         FOR UPDATE
                        """
                    ),
                    {"sid": str(ctx.scope_id), "did": str(decision_id)},
                )
                .mappings()
                .first()
            )
            if alert is None:
                raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Alert for decision not found")

            existing_case = conn.execute(
                text("SELECT id FROM fs_private.cases WHERE scope_id = :sid AND alert_id = :aid"),
                {"sid": str(ctx.scope_id), "aid": str(alert["alert_id"])},
            ).scalar_one_or_none()
            if existing_case is not None:
                raise ApiError(status_code=409, code="CASE_EXISTS", message="Case already created for this decision alert")

            case_id = uuid4()
            submitted_hash = compute_approval_target_hash(
                "CASE",
                {
                    "scope_id": str(ctx.scope_id),
                    "case_id": str(case_id),
                    "revision_no": 1,
                    "proposed_disposition": proposed_disposition,
                    "reason": reason,
                },
            )
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.cases (
                        id, scope_id, alert_id, assignee_id, state, current_revision
                    ) VALUES (
                        :cid, :sid, :aid, :maker, 'PENDING_APPROVAL', 1
                    )
                    """
                ),
                {
                    "cid": str(case_id),
                    "sid": str(ctx.scope_id),
                    "aid": str(alert["alert_id"]),
                    "maker": str(ctx.subject),
                },
            )
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.case_revisions (
                        case_id, revision_no, scope_id, maker, proposed_disposition,
                        submitted_hash, reason, submitted_at
                    ) VALUES (
                        :cid, 1, :sid, :maker, :disp, :shash, :reason, :ts
                    )
                    """
                ),
                {
                    "cid": str(case_id),
                    "sid": str(ctx.scope_id),
                    "maker": str(ctx.subject),
                    "disp": proposed_disposition,
                    "shash": submitted_hash,
                    "reason": reason,
                    "ts": ref_now,
                },
            )
            conn.execute(
                text("UPDATE fs_private.alerts SET state = 'LINKED', version = version + 1 WHERE scope_id = :sid AND id = :aid"),
                {"sid": str(ctx.scope_id), "aid": str(alert["alert_id"])},
            )
            tracker.acquire(LockClass.BUSINESS_AUDIT_OUTBOX, f"audit:case:{case_id}")
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.audit_logs (
                        id, scope_id, actor_id, action, target_type, target_id, before_after, correlation_id
                    ) VALUES (
                        :id, :sid, :actor, 'CASE_SUBMITTED', 'CASE', :cid, CAST(:ba AS jsonb), :corr
                    )
                    """
                ),
                {
                    "id": str(uuid4()),
                    "sid": str(ctx.scope_id),
                    "actor": str(ctx.subject),
                    "cid": str(case_id),
                    "ba": json.dumps({"revision": 1, "submitted_hash": submitted_hash}),
                    "corr": str(corr),
                },
            )
            return {
                "case_id": str(case_id),
                "revision_no": 1,
                "state": "PENDING_APPROVAL",
                "target_hash": submitted_hash,
            }

    def submit_policy_version(
        self,
        ctx: AuthorizedContext,
        *,
        name: str,
        config: dict[str, Any],
    ) -> dict[str, Any]:
        """Create a SUBMITTED policy version in scope for dual-control IS-07 approval tests."""
        with self.db.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, tracker):
            tracker.acquire(LockClass.PRINCIPAL_SCOPE, f"scope:{ctx.scope_id}")
            self._assert_scope_active_locked(conn, ctx.scope_id, datetime.now(timezone.utc))

            policy_id = uuid4()
            pv_id = uuid4()
            tracker.acquire(LockClass.CAPACITY_APPROVAL, f"policy_submit:{pv_id}")
            policy_hash = compute_approval_target_hash(
                "POLICY",
                {"scope_id": str(ctx.scope_id), "policy_id": str(policy_id), "version": 1, "config": config},
            )
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.policies (id, scope_id, name, dataset_profile)
                    VALUES (:pid, :sid, :name, 'synthetic_demo')
                    """
                ),
                {"pid": str(policy_id), "sid": str(ctx.scope_id), "name": name},
            )
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.policy_versions (
                        id, scope_id, policy_id, version, hash, status, config, maker
                    ) VALUES (
                        :pvid, :sid, :pid, 1, :phash, 'SUBMITTED', CAST(:cfg AS jsonb), :maker
                    )
                    """
                ),
                {
                    "pvid": str(pv_id),
                    "sid": str(ctx.scope_id),
                    "pid": str(policy_id),
                    "phash": policy_hash,
                    "cfg": json.dumps(config),
                    "maker": str(ctx.subject),
                },
            )
            return {
                "policy_id": str(policy_id),
                "policy_version_id": str(pv_id),
                "version": 1,
                "target_hash": policy_hash,
                "status": "SUBMITTED",
            }

    def stage_release_bundle(
        self,
        ctx: AuthorizedContext,
        *,
        policy_version_id: UUID,
        artifact_hash: str = MODEL_ARTIFACT_SHA256,
        golden_report_hash: str = P1_GOLDEN_HASH,
    ) -> dict[str, Any]:
        """Stage a SHADOW_TESTED release bundle for strict FSC-03 IS-08 HUMAN maker-checker activation."""
        bundle_id = uuid4()
        with self.db.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, tracker):
            tracker.acquire(LockClass.PRINCIPAL_SCOPE, f"scope:{ctx.scope_id}")
            self._assert_scope_active_locked(conn, ctx.scope_id, datetime.now(timezone.utc))

            tracker.acquire(LockClass.CAPACITY_APPROVAL, f"bundle_stage:{bundle_id}")
            pv = (
                conn.execute(
                    text(
                        """
                        SELECT id, hash, status
                          FROM fs_private.policy_versions
                         WHERE scope_id = :sid AND id = :pvid
                         FOR UPDATE
                        """
                    ),
                    {"sid": str(ctx.scope_id), "pvid": str(policy_version_id)},
                )
                .mappings()
                .first()
            )
            if pv is None or pv["status"] not in {"APPROVED", "ACTIVE"}:
                raise ApiError(
                    status_code=409,
                    code="INVALID_STATE",
                    message="Release bundle requires an APPROVED or ACTIVE policy version",
                )

            manifest = {
                "bundle_id": str(bundle_id),
                "scope_id": str(ctx.scope_id),
                "policy_version_id": str(policy_version_id),
                "policy_hash": pv["hash"],
                "model_content_hash": P1_CONTENT_HASH,
                "artifact_hash": artifact_hash,
                "golden_report_hash": golden_report_hash,
                "maker_actor_id": str(ctx.subject),
                "dataset_profile": "synthetic_demo",
            }
            content_hash = compute_content_hash(manifest)
            manifest["content_hash"] = content_hash

            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.release_bundles (
                        id, scope_id, model_version_id, feature_manifest_id, calibration_id,
                        policy_version_id, content_hash, manifest, status
                    ) VALUES (
                        :bid, :sid, :mvid, :fmid, :cid, :pvid, :chash, CAST(:man AS jsonb), 'SHADOW_TESTED'
                    )
                    """
                ),
                {
                    "bid": str(bundle_id),
                    "sid": str(ctx.scope_id),
                    "mvid": str(DEFAULT_MODEL_VERSION_UUID),
                    "fmid": str(DEFAULT_FEATURE_MANIFEST_UUID),
                    "cid": str(DEFAULT_CALIBRATION_UUID),
                    "pvid": str(policy_version_id),
                    "chash": content_hash,
                    "man": json.dumps(manifest),
                },
            )
            return {
                "bundle_id": str(bundle_id),
                "content_hash": content_hash,
                "status": "SHADOW_TESTED",
                "maker_actor_id": str(ctx.subject),
            }

    def approve_governance_target(
        self,
        ctx: AuthorizedContext,
        *,
        target_type: str,
        target_id: UUID,
        target_revision: int = 1,
        target_hash: str,
        result: str = "APPROVED",
        reason: str = "Dual-control checker verification",
        environment: str = "LOCAL",
        verified_artifact_hash: str = MODEL_ARTIFACT_SHA256,
        expected_pointer_revision: int | None = None,
        simulated: bool = False,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Execute IS-07 / IS-08 maker-checker approval and FSC-03 bundle pointer swap."""
        if target_type not in {"CASE", "POLICY", "BUNDLE"}:
            raise ApiError(status_code=422, code="VALIDATION_ERROR", message="target_type must be CASE, POLICY, or BUNDLE")
        if result not in {"APPROVED", "REJECTED", "RETURNED"}:
            raise ApiError(status_code=422, code="VALIDATION_ERROR", message="Invalid approval result")
        if environment not in {"LOCAL", "PUBLIC"}:
            raise ApiError(status_code=422, code="VALIDATION_ERROR", message="Invalid environment")
        if not reason or len(reason) < 3:
            raise ApiError(status_code=422, code="VALIDATION_ERROR", message="Approval reason required")
        if simulated:
            raise ApiError(
                status_code=403,
                code="FORBIDDEN",
                message="Simulated approvals rejected on HUMAN governance endpoint",
            )

        ref_now = now or datetime.now(timezone.utc)
        corr = uuid4()

        with self.db.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, tracker):
            tracker.acquire(LockClass.PRINCIPAL_SCOPE, f"scope:{ctx.scope_id}")
            self._assert_scope_active_locked(conn, ctx.scope_id, ref_now)

            if target_type == "CASE":
                linked_run_id = conn.execute(
                    text(
                        """
                        SELECT rs.run_id
                          FROM fs_private.cases c
                          JOIN fs_private.alerts a ON a.scope_id = c.scope_id AND a.id = c.alert_id
                          JOIN fs_private.review_slots rs ON rs.scope_id = a.scope_id AND rs.decision_id = a.decision_id
                         WHERE c.scope_id = :sid AND c.id = :cid
                        """
                    ),
                    {"sid": str(ctx.scope_id), "cid": str(target_id)},
                ).scalar_one_or_none()
                if result == "APPROVED" and linked_run_id is not None:
                    self._lock_run_row(conn, tracker, ctx.scope_id, UUID(str(linked_run_id)))

                tracker.acquire(LockClass.CAPACITY_APPROVAL, f"approve:CASE:{target_id}:{target_revision}")
                case_row = (
                    conn.execute(
                        text(
                            """
                            SELECT c.id, c.alert_id, c.state, c.current_revision,
                                   r.maker, r.checker, r.proposed_disposition, r.submitted_hash
                              FROM fs_private.cases c
                              JOIN fs_private.case_revisions r
                                ON r.scope_id = c.scope_id AND r.case_id = c.id AND r.revision_no = :rev
                             WHERE c.scope_id = :sid AND c.id = :cid
                             FOR UPDATE OF c, r
                            """
                        ),
                        {"sid": str(ctx.scope_id), "cid": str(target_id), "rev": target_revision},
                    )
                    .mappings()
                    .first()
                )
                if case_row is None:
                    raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Case revision not found")
                if case_row["state"] != "PENDING_APPROVAL":
                    raise ApiError(
                        status_code=409,
                        code="INVALID_STATE",
                        message=f"Case in state {case_row['state']} cannot be decided",
                    )
                if UUID(str(case_row["maker"])) == ctx.subject:
                    raise ApiError(status_code=403, code="FORBIDDEN", message="Maker cannot approve own case revision")
                if case_row["submitted_hash"] != target_hash:
                    raise ApiError(status_code=409, code="TARGET_HASH_MISMATCH", message="Submitted hash mismatch")

                app_id = uuid4()
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.approvals (
                            id, scope_id, target_type, case_id, revision_no,
                            target_hash, target_revision, simulated, maker, checker, result, reason
                        ) VALUES (
                            :aid, :sid, 'CASE', :cid, :rev,
                            :thash, :trev, :sim, :maker, :checker, :res, :reason
                        )
                        """
                    ),
                    {
                        "aid": str(app_id),
                        "sid": str(ctx.scope_id),
                        "cid": str(target_id),
                        "rev": target_revision,
                        "thash": target_hash,
                        "trev": target_revision,
                        "sim": bool(simulated),
                        "maker": str(case_row["maker"]),
                        "checker": str(ctx.subject),
                        "res": result,
                        "reason": reason,
                    },
                )
                new_case_state = "CLOSED" if result == "APPROVED" else "RETURNED"
                final_disp = case_row["proposed_disposition"] if result == "APPROVED" else None
                conn.execute(
                    text(
                        """
                        UPDATE fs_private.case_revisions
                           SET checker = :checker,
                               final_disposition = :fdisp,
                               approved_at = :ts
                         WHERE scope_id = :sid AND case_id = :cid AND revision_no = :rev
                        """
                    ),
                    {
                        "checker": str(ctx.subject),
                        "fdisp": final_disp,
                        "ts": ref_now,
                        "sid": str(ctx.scope_id),
                        "cid": str(target_id),
                        "rev": target_revision,
                    },
                )
                conn.execute(
                    text(
                        """
                        UPDATE fs_private.cases
                           SET state = :st,
                               closed_at = CASE WHEN :st = 'CLOSED' THEN :ts ELSE closed_at END,
                               version = version + 1,
                               updated_at = now()
                         WHERE scope_id = :sid AND id = :cid
                        """
                    ),
                    {"st": new_case_state, "ts": ref_now, "sid": str(ctx.scope_id), "cid": str(target_id)},
                )

                # Release linked review slot deterministically when case closes (C(t) decrements by 1).
                slot = (
                    conn.execute(
                        text(
                            """
                            SELECT rs.id AS slot_id, rs.run_id, rs.state
                              FROM fs_private.alerts a
                              JOIN fs_private.review_slots rs
                                ON rs.scope_id = a.scope_id AND rs.decision_id = a.decision_id
                             WHERE a.scope_id = :sid AND a.id = :aid
                             FOR UPDATE OF rs
                            """
                        ),
                        {"sid": str(ctx.scope_id), "aid": str(case_row["alert_id"])},
                    )
                    .mappings()
                    .first()
                )
                slot_released = False
                if result == "APPROVED" and slot is not None and slot["state"] != "RELEASED":
                    conn.execute(
                        text(
                            """
                            UPDATE fs_private.review_slots
                               SET state = 'RELEASED', released_at = :ts
                             WHERE scope_id = :sid AND id = :slid
                            """
                        ),
                        {"ts": ref_now, "sid": str(ctx.scope_id), "slid": str(slot["slot_id"])},
                    )
                    conn.execute(
                        text(
                            """
                            UPDATE fs_private.replay_runs
                               SET active_review_count = GREATEST(0, active_review_count - 1),
                                   state = CASE WHEN state = 'PAUSED_CAPACITY' THEN 'RUNNING' ELSE state END,
                                   version = version + 1
                             WHERE scope_id = :sid AND id = :rid
                            """
                        ),
                        {"sid": str(ctx.scope_id), "rid": str(slot["run_id"])},
                    )
                    slot_released = True

                tracker.acquire(LockClass.BUSINESS_AUDIT_OUTBOX, f"audit:approve:{app_id}")
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.audit_logs (
                            id, scope_id, actor_id, action, target_type, target_id, before_after, correlation_id
                        ) VALUES (
                            :id, :sid, :actor, 'CASE_APPROVAL_DECIDED', 'CASE', :cid, CAST(:ba AS jsonb), :corr
                        )
                        """
                    ),
                    {
                        "id": str(uuid4()),
                        "sid": str(ctx.scope_id),
                        "actor": str(ctx.subject),
                        "cid": str(target_id),
                        "ba": json.dumps({"result": result, "case_state": new_case_state, "slot_released": slot_released}),
                        "corr": str(corr),
                    },
                )
                return {
                    "approval_id": str(app_id),
                    "target_type": "CASE",
                    "target_id": str(target_id),
                    "result": result,
                    "case_state": new_case_state,
                    "slot_released": slot_released,
                }

            if target_type == "POLICY":
                tracker.acquire(LockClass.CAPACITY_APPROVAL, f"approve:POLICY:{target_id}:{target_revision}")
                pv = (
                    conn.execute(
                        text(
                            """
                            SELECT id, policy_id, version, hash, status, maker
                              FROM fs_private.policy_versions
                             WHERE scope_id = :sid AND id = :pvid
                             FOR UPDATE
                            """
                        ),
                        {"sid": str(ctx.scope_id), "pvid": str(target_id)},
                    )
                    .mappings()
                    .first()
                )
                if pv is None:
                    raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Policy version not found")
                if pv["status"] != "SUBMITTED":
                    raise ApiError(
                        status_code=409,
                        code="INVALID_STATE",
                        message=f"Policy version in status {pv['status']} cannot be decided",
                    )
                if UUID(str(pv["maker"])) == ctx.subject:
                    raise ApiError(status_code=403, code="FORBIDDEN", message="Maker cannot approve own policy version")
                if pv["hash"] != target_hash or int(pv["version"]) != target_revision:
                    raise ApiError(status_code=409, code="TARGET_HASH_MISMATCH", message="Policy hash/revision mismatch")

                app_id = uuid4()
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.approvals (
                            id, scope_id, target_type, policy_version_id,
                            target_hash, target_revision, simulated, maker, checker, result, reason
                        ) VALUES (
                            :aid, :sid, 'POLICY', :pvid,
                            :thash, :trev, :sim, :maker, :checker, :res, :reason
                        )
                        """
                    ),
                    {
                        "aid": str(app_id),
                        "sid": str(ctx.scope_id),
                        "pvid": str(target_id),
                        "thash": target_hash,
                        "trev": target_revision,
                        "sim": bool(simulated),
                        "maker": str(pv["maker"]),
                        "checker": str(ctx.subject),
                        "res": result,
                        "reason": reason,
                    },
                )
                next_pv_status = "APPROVED" if result == "APPROVED" else "REJECTED"
                conn.execute(
                    text(
                        """
                        UPDATE fs_private.policy_versions
                           SET status = :st, updated_at = now()
                         WHERE scope_id = :sid AND id = :pvid
                        """
                    ),
                    {"st": next_pv_status, "sid": str(ctx.scope_id), "pvid": str(target_id)},
                )
                tracker.acquire(LockClass.BUSINESS_AUDIT_OUTBOX, f"audit:approve:{app_id}")
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.audit_logs (
                            id, scope_id, actor_id, action, target_type, target_id, before_after, correlation_id
                        ) VALUES (
                            :id, :sid, :actor, 'POLICY_APPROVAL_DECIDED', 'POLICY', :pvid, CAST(:ba AS jsonb), :corr
                        )
                        """
                    ),
                    {
                        "id": str(uuid4()),
                        "sid": str(ctx.scope_id),
                        "actor": str(ctx.subject),
                        "pvid": str(target_id),
                        "ba": json.dumps({"result": result, "status": next_pv_status, "hash": target_hash}),
                        "corr": str(corr),
                    },
                )
                return {
                    "approval_id": str(app_id),
                    "target_type": "POLICY",
                    "target_id": str(target_id),
                    "result": result,
                    "status": next_pv_status,
                }

            # target_type == "BUNDLE" (IS-08 / FSC-03 strict HUMAN non-simulated governance & pointer CAS).
            actor_kind = conn.execute(
                text("SELECT actor_kind FROM fs_private.profiles WHERE subject = :subj"),
                {"subj": str(ctx.subject)},
            ).scalar_one_or_none()
            if simulated or actor_kind != "HUMAN":
                raise ApiError(
                    status_code=403,
                    code="FORBIDDEN",
                    message="Global BUNDLE activation requires non-simulated HUMAN checker",
                )
            tracker.acquire(LockClass.CAPACITY_APPROVAL, f"approve:BUNDLE:{target_id}:{target_revision}")
            bundle_row = (
                conn.execute(
                    text(
                        """
                        SELECT rb.id, rb.policy_version_id, rb.content_hash, rb.manifest, rb.status
                          FROM fs_private.release_bundles rb
                         WHERE rb.scope_id = :sid AND rb.id = :bid
                         FOR UPDATE OF rb
                        """
                    ),
                    {"sid": str(ctx.scope_id), "bid": str(target_id)},
                )
                .mappings()
                .first()
            )
            if bundle_row is None:
                raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Release bundle not found")
            if bundle_row["status"] not in {"SHADOW_TESTED", "APPROVED"}:
                raise ApiError(
                    status_code=409,
                    code="INVALID_STATE",
                    message=f"Release bundle in status {bundle_row['status']} cannot be decided",
                )

            manifest = dict(bundle_row["manifest"] or {})
            maker_id = manifest.get("maker_actor_id")
            if not maker_id or UUID(str(maker_id)) == ctx.subject:
                raise ApiError(status_code=403, code="FORBIDDEN", message="Maker cannot approve own release bundle")
            if bundle_row["content_hash"] != target_hash:
                raise ApiError(status_code=409, code="TARGET_HASH_MISMATCH", message="Bundle content hash mismatch")

            ptr_row = (
                conn.execute(
                    text(
                        """
                        SELECT activation_id, policy_activation_id, version
                          FROM fs_private.active_pointers
                         WHERE scope_id = :sid AND environment = :env AND dataset_profile = 'synthetic_demo'
                         FOR UPDATE
                        """
                    ),
                    {"sid": str(ctx.scope_id), "env": environment},
                )
                .mappings()
                .first()
            )
            current_rev = int(ptr_row["version"]) if ptr_row is not None else 0
            if ptr_row is not None and expected_pointer_revision is None:
                raise ApiError(
                    status_code=422,
                    code="VALIDATION_ERROR",
                    message="expected_pointer_revision required for CAS bundle activation",
                )
            if expected_pointer_revision is not None and current_rev != expected_pointer_revision:
                raise ApiError(
                    status_code=409,
                    code="VERSION_CONFLICT",
                    message="Active pointer revision mismatch at CAS check",
                )

            app_id = uuid4()
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.approvals (
                        id, scope_id, target_type, bundle_id,
                        target_hash, target_revision, simulated, maker, checker, result, reason
                    ) VALUES (
                        :aid, :sid, 'BUNDLE', :bid,
                        :thash, :trev, false, :maker, :checker, :res, :reason
                    )
                    """
                ),
                {
                    "aid": str(app_id),
                    "sid": str(ctx.scope_id),
                    "bid": str(target_id),
                    "thash": target_hash,
                    "trev": target_revision,
                    "maker": str(maker_id),
                    "checker": str(ctx.subject),
                    "res": result,
                    "reason": reason,
                },
            )
            if result != "APPROVED":
                conn.execute(
                    text("UPDATE fs_private.release_bundles SET status = 'REJECTED', updated_at = now() WHERE scope_id = :sid AND id = :bid"),
                    {"sid": str(ctx.scope_id), "bid": str(target_id)},
                )
                return {
                    "approval_id": str(app_id),
                    "target_type": "BUNDLE",
                    "target_id": str(target_id),
                    "result": result,
                    "status": "REJECTED",
                }

            deployment_ref = f"{environment.lower()}://fraudshield/bundles/{target_id}"
            verified_at_iso = ref_now.isoformat()
            envelope: dict[str, Any] = {
                "scope_id": str(ctx.scope_id),
                "bundle_id": str(target_id),
                "content_hash": bundle_row["content_hash"],
                "approval_id": str(app_id),
                "approval_target_hash": target_hash,
                "approval_result": "APPROVED",
                "environment": environment,
                "dataset_profile": str(manifest.get("dataset_profile", "synthetic_demo")),
                "deployment_ref": deployment_ref,
                "artifact_hash": verified_artifact_hash,
                "golden_report_hash": str(manifest.get("golden_report_hash", P1_GOLDEN_HASH)),
                "verified_at": verified_at_iso,
            }
            try:
                envelope_hash = compute_release_envelope_hash(envelope)
                envelope["release_envelope_hash"] = envelope_hash
                new_ptr = verify_and_activate_bundle(
                    manifest=manifest,
                    approval={
                        "target_kind": "BUNDLE",
                        "approval_id": str(app_id),
                        "result": "APPROVED",
                        "target_hash": target_hash,
                        "maker_actor_id": str(maker_id),
                        "checker_actor_id": str(ctx.subject),
                        "checker_actor_type": str(actor_kind),
                        "simulated": False,
                    },
                    envelope=envelope,
                    verified_artifact_hash=verified_artifact_hash,
                    pointer=RegistryPointer(
                        environment=environment,
                        active_bundle_id=None,
                        active_content_hash=None,
                        active_envelope_hash=None,
                        revision=current_rev,
                    ),
                    expected_revision=current_rev,
                )
            except BundleActivationError as exc:
                status_code = 403 if exc.code == "FORBIDDEN" else 409
                raise ApiError(status_code=status_code, code=exc.code, message=str(exc)) from exc

            pa_id = uuid4()
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.policy_activations (
                        id, scope_id, policy_version_id, bundle_id, approval_id, effective_at, replaced_id
                    ) VALUES (
                        :paid, :sid, :pvid, :bid, :aid, :eff, :rep
                    )
                    """
                ),
                {
                    "paid": str(pa_id),
                    "sid": str(ctx.scope_id),
                    "pvid": str(bundle_row["policy_version_id"]),
                    "bid": str(target_id),
                    "aid": str(app_id),
                    "eff": ref_now,
                    "rep": str(ptr_row["policy_activation_id"]) if ptr_row is not None else None,
                },
            )
            conn.execute(
                text(
                    """
                    UPDATE fs_private.policy_versions
                       SET status = 'ACTIVE', updated_at = now()
                     WHERE scope_id = :sid AND id = :pvid
                    """
                ),
                {"sid": str(ctx.scope_id), "pvid": str(bundle_row["policy_version_id"])},
            )
            ma_id = uuid4()
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.model_activations (
                        id, scope_id, environment, dataset_profile, bundle_id, approval_id,
                        deployment_ref, artifact_hash, content_hash, release_envelope_hash,
                        verified_at, golden_report_hash, effective_at, previous_id
                    ) VALUES (
                        :maid, :sid, :env, 'synthetic_demo', :bid, :aid,
                        :dref, :ahash, :chash, :ehash, :vat, :ghash, :eff, :prev
                    )
                    """
                ),
                {
                    "maid": str(ma_id),
                    "sid": str(ctx.scope_id),
                    "env": environment,
                    "bid": str(target_id),
                    "aid": str(app_id),
                    "dref": deployment_ref,
                    "ahash": verified_artifact_hash,
                    "chash": bundle_row["content_hash"],
                    "ehash": envelope_hash,
                    "vat": ref_now,
                    "ghash": str(manifest.get("golden_report_hash", P1_GOLDEN_HASH)),
                    "eff": ref_now,
                    "prev": str(ptr_row["activation_id"]) if ptr_row is not None else None,
                },
            )
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.active_pointers (
                        scope_id, environment, dataset_profile, activation_id, policy_activation_id, version, updated_at
                    ) VALUES (
                        :sid, :env, 'synthetic_demo', :maid, :paid, :ver, now()
                    )
                    ON CONFLICT (scope_id, environment, dataset_profile) DO UPDATE
                       SET activation_id = :maid,
                           policy_activation_id = :paid,
                           version = :ver,
                           updated_at = now()
                    """
                ),
                {
                    "sid": str(ctx.scope_id),
                    "env": environment,
                    "maid": str(ma_id),
                    "paid": str(pa_id),
                    "ver": new_ptr.revision,
                },
            )
            conn.execute(
                text(
                    """
                    UPDATE fs_private.release_bundles
                       SET status = 'ACTIVE', updated_at = now()
                     WHERE scope_id = :sid AND id = :bid
                    """
                ),
                {"sid": str(ctx.scope_id), "bid": str(target_id)},
            )
            tracker.acquire(LockClass.BUSINESS_AUDIT_OUTBOX, f"audit:approve:{app_id}")
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.audit_logs (
                        id, scope_id, actor_id, action, target_type, target_id, before_after, correlation_id
                    ) VALUES (
                        :id, :sid, :actor, 'BUNDLE_ACTIVATED', 'BUNDLE', :bid, CAST(:ba AS jsonb), :corr
                    )
                    """
                ),
                {
                    "id": str(uuid4()),
                    "sid": str(ctx.scope_id),
                    "actor": str(ctx.subject),
                    "bid": str(target_id),
                    "ba": json.dumps({"pointer_revision": new_ptr.revision, "envelope_hash": envelope_hash}),
                    "corr": str(corr),
                },
            )
            return {
                "approval_id": str(app_id),
                "target_type": "BUNDLE",
                "target_id": str(target_id),
                "result": "APPROVED",
                "status": "ACTIVE",
                "pointer_revision": new_ptr.revision,
                "release_envelope_hash": envelope_hash,
            }

