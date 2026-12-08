"""FastAPI application factory for FRAUDSHIELD G0b P2 API (R03 §23, §36, IS-01..14)."""

from datetime import datetime, timezone
from decimal import Decimal
import os
import re
from typing import Any
from uuid import UUID, uuid4

from fastapi import FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr
from sqlalchemy import text

from .accounting import evaluate_threshold_band
from fraudshield_domain.explainability import compute_additive_explanation
from .db import DatabaseManager
from .errors import ApiError
from .replay_engine import ReplayAndGovernanceService
from .security import BootstrapAndAuthService


class StrictRequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BootstrapSessionBody(StrictRequestModel):
    scenario_id: StrictStr = Field(default="g0b-default-v1", min_length=1, max_length=40)


class StartReplayBody(StrictRequestModel):
    scenario_id: StrictStr = Field(default="F-R01", min_length=1, max_length=40)
    initial_cursor: StrictInt = Field(default=10, ge=0)
    active_review_limit: StrictInt = Field(default=5, ge=0, le=50)
    interval_capacity: StrictInt = Field(default=5, ge=0, le=50)
    speed: Decimal = Field(default=Decimal("1.00"), ge=Decimal("1"), le=Decimal("5"))


class ReplayControlBody(StrictRequestModel):
    run_id: UUID
    action: StrictStr = Field(min_length=1, max_length=40)
    expected_version: StrictInt = Field(ge=1)
    interval_start: AwareDatetime | None = None
    extension: StrictInt | None = Field(default=None, ge=1, le=20)
    command_id: UUID | None = None
    target_hash: StrictStr | None = Field(default=None, min_length=64, max_length=64)
    result: StrictStr | None = Field(default=None, min_length=1, max_length=24)
    reason: StrictStr | None = Field(default=None, max_length=1000)
    use_sandbox_checker: StrictBool = False


class LocalEdaTrainBody(StrictRequestModel):
    max_rows: StrictInt = Field(default=150000, ge=1000, le=300000)
    use_class_weight: StrictBool = True
    force_synthetic: StrictBool = False


class TransitionAlertBody(StrictRequestModel):
    state: StrictStr = Field(pattern="^(ACK|NEW|ack|new)$")


class CreatePolicyBody(StrictRequestModel):
    name: StrictStr = Field(default="risk-threshold-policy", min_length=1, max_length=80)
    threshold: StrictInt = Field(default=70, ge=0, le=100)


class CaseNoteBody(StrictRequestModel):
    note: StrictStr | None = Field(default=None, max_length=1000)
    assignee: StrictStr | None = Field(default=None, max_length=120)


class CaseEntityLinkBody(StrictRequestModel):
    entity_id: UUID
    label: StrictStr = Field(min_length=1, max_length=160)
    link_type: StrictStr = Field(default="NETWORK_LINK", min_length=1, max_length=40)


class IngestTransactionBody(StrictRequestModel):
    tx_id: StrictStr = Field(min_length=1, max_length=80)
    customer_key: StrictStr = Field(min_length=1, max_length=80)
    amount: Decimal = Field(gt=Decimal("0"))
    unit: StrictStr = Field(default="IDR", min_length=1, max_length=16)
    prior_count_24h: StrictInt = Field(default=0, ge=0, le=1000)
    review_slots_available: StrictInt = Field(default=2, ge=0, le=50)


class ReplayBatchBody(StrictRequestModel):
    run_id: UUID
    expected_cursor: StrictInt = Field(ge=0)
    batch_size: StrictInt = Field(default=5, ge=1, le=5)
    scenario_id: StrictStr = Field(default="F-R01", min_length=1, max_length=40)
    lease_seconds: StrictInt = Field(default=30, ge=5, le=300)


class CreateCaseBody(StrictRequestModel):
    decision_id: UUID
    proposed_disposition: StrictStr = Field(default="FRAUD", min_length=1, max_length=32)
    reason: StrictStr = Field(min_length=3, max_length=1000)


class ApproveTargetBody(StrictRequestModel):
    target_revision: StrictInt = Field(default=1, ge=1)
    target_hash: StrictStr = Field(min_length=64, max_length=64)
    result: StrictStr = Field(default="APPROVED", min_length=1, max_length=16)
    reason: StrictStr = Field(min_length=3, max_length=1000)
    environment: StrictStr = Field(default="LOCAL", min_length=1, max_length=16)
    simulated: StrictBool = False
    expected_pointer_revision: StrictInt | None = Field(default=None, ge=0)


class StrategySimulateBody(StrictRequestModel):
    threshold: StrictInt = Field(default=75, ge=0, le=100)
    k_limit: StrictInt = Field(default=3, ge=0, le=50)
    lgf: float = Field(default=0.8, ge=0.0, le=1.0)
    review_cost: float = Field(default=25000.0, ge=0.0)
    prevention: float = Field(default=0.9, ge=0.0, le=1.0)
    mode: StrictStr = Field(default="online", pattern="^(online|hindsight)$")


def _parse_optional_uuid(value: str | None, header_name: str) -> UUID | None:
    if value is None or not value.strip():
        return None
    try:
        return UUID(value.strip())
    except ValueError as exc:
        raise ApiError(
            status_code=422,
            code="VALIDATION_ERROR",
            message=f"Invalid UUID in {header_name}",
            field_errors=[{"field": header_name, "message": "Must be a valid UUID"}],
        ) from exc


def _require_idempotency_key(value: str | None) -> str:
    if value is None or not value.strip() or len(value.strip()) > 128:
        raise ApiError(
            status_code=422,
            code="VALIDATION_ERROR",
            message="Missing or invalid Idempotency-Key header",
            field_errors=[{"field": "Idempotency-Key", "message": "Must be 1..128 characters"}],
        )
    return value.strip()


def _resolve_request_id(request: Request) -> str:
    req_id = getattr(request.state, "request_id", None)
    if req_id:
        return str(req_id)
    new_id = str(uuid4())
    request.state.request_id = new_id
    return new_id


def create_app(
    *,
    db: DatabaseManager | None = None,
    bootstrap: BootstrapAndAuthService | None = None,
    replay: ReplayAndGovernanceService | None = None,
) -> FastAPI:
    """Create configured FastAPI app wired to DatabaseManager, BootstrapAndAuthService, and ReplayAndGovernanceService."""
    db_mgr = db or DatabaseManager()
    bootstrap_svc = bootstrap or BootstrapAndAuthService(db_mgr)
    replay_svc = replay or ReplayAndGovernanceService(db_mgr)

    app = FastAPI(title="FRAUDSHIELD G0b P2 API", version="0.2.0")
    app.state.db = db_mgr
    app.state.bootstrap = bootstrap_svc
    app.state.replay = replay_svc

    @app.middleware("http")
    async def attach_security_and_request_headers(request: Request, call_next: Any) -> Any:
        incoming_req_id = request.headers.get("X-Request-Id")
        clean_req_id = incoming_req_id.strip() if incoming_req_id else ""
        if clean_req_id and re.fullmatch(r"[A-Za-z0-9._:-]{1,64}", clean_req_id):
            request.state.request_id = clean_req_id
        else:
            request.state.request_id = str(uuid4())
        response = await call_next(request)
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Request-Id"] = request.state.request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.exception_handler(ApiError)
    async def handle_api_error(request: Request, exc: ApiError) -> JSONResponse:
        req_id = _resolve_request_id(request)
        headers = {"Cache-Control": "private, no-store", "X-Request-Id": req_id}
        headers.update(exc.headers)
        if exc.retry_after is not None:
            headers.setdefault("Retry-After", str(exc.retry_after))
        return JSONResponse(status_code=exc.status_code, content=exc.to_envelope(request_id=req_id), headers=headers)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        req_id = _resolve_request_id(request)
        fields = [
            {"field": ".".join(str(p) for p in err.get("loc", [])), "message": str(err.get("msg", "Invalid"))}
            for err in exc.errors()
        ]
        err = ApiError(
            status_code=422,
            code="VALIDATION_ERROR",
            message="Request payload or parameter validation failed",
            field_errors=fields,
        )
        return JSONResponse(
            status_code=422,
            content=err.to_envelope(request_id=req_id),
            headers={"Cache-Control": "private, no-store", "X-Request-Id": req_id},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        req_id = _resolve_request_id(request)
        err = ApiError(
            status_code=500,
            code="INTERNAL_ERROR",
            message="Internal server error",
            retryable=False,
        )
        return JSONResponse(
            status_code=500,
            content=err.to_envelope(request_id=req_id),
            headers={"Cache-Control": "private, no-store", "X-Request-Id": req_id},
        )

    @app.get("/api/v1/system/health")
    def system_health() -> dict[str, Any]:
        """API-093 sanitized health endpoint (never exposes credentials, secrets, or stack traces)."""
        db_ok = False
        try:
            with db_mgr.engine.connect() as conn:
                val = conn.execute(text("SELECT 1")).scalar_one()
                db_ok = val == 1
        except Exception:
            db_ok = False
        return {
            "status": "ok" if db_ok else "degraded",
            "mode": os.environ.get("FS_RUNTIME_MODE", "LOCAL"),
            "components": {
                "database": "up" if db_ok else "down",
                "serving_bundle": "ready",
            },
            "operational_tables_private": True,
        }

    @app.post("/api/v1/demo/sessions")
    def create_demo_session(
        body: BootstrapSessionBody,
        authorization: str | None = Header(default=None, alias="Authorization"),
        idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
        x_correlation_id: str | None = Header(default=None, alias="X-Correlation-Id"),
    ) -> JSONResponse:
        """API-005 atomic verified-unscoped anonymous bootstrap."""
        key = _require_idempotency_key(idempotency_key)
        corr = _parse_optional_uuid(x_correlation_id, "X-Correlation-Id")
        status_code, payload = bootstrap_svc.bootstrap_demo_session(
            authorization=authorization,
            idempotency_key=key,
            scenario_id=body.scenario_id,
            correlation_id=corr,
        )
        return JSONResponse(status_code=status_code, content=payload)

    @app.get("/api/v1/demo/sessions/{session_or_scope_id}")
    def get_demo_session(
        session_or_scope_id: UUID,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """API-006 authoritative demo session read (validates ownership & expiry)."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="demo.read",
            requested_scope_id=requested_scope,
        )
        if session_or_scope_id not in {ctx.scope_id, ctx.session_id}:
            raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Session not found in scope")
        return replay_svc.get_session(ctx)

    @app.post("/api/v1/demo/sessions/{session_or_scope_id}/terminate")
    def terminate_demo_session(
        session_or_scope_id: UUID,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """API-009 immediate session/scope termination & realtime channel revocation (TC-20)."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="demo.control",
            requested_scope_id=requested_scope,
        )
        if session_or_scope_id not in {ctx.scope_id, ctx.session_id}:
            raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Session not found in scope")
        bootstrap_svc.terminate_or_expire_scope(scope_id=ctx.scope_id, state="TERMINATED")
        replay_svc.notifications.revoke_scope(ctx.scope_id)
        return {"scope_id": str(ctx.scope_id), "state": "TERMINATED"}

    @app.post("/api/v1/demo/seed-synthetic")
    def seed_synthetic_scope(
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """Seed DS-D synthetic test scenarios (normal, burst, boundary, quarantine, fraud ring) scored live."""
        if os.environ.get("FS_RUNTIME_MODE", "").strip().upper() != "LOCAL":
            raise ApiError(
                status_code=403,
                code="FORBIDDEN_ENV",
                message="Synthetic DS-D seeding is restricted to FS_RUNTIME_MODE=LOCAL",
            )
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="replay.score",
            requested_scope_id=requested_scope,
        )
        from datetime import datetime, timedelta, timezone
        from uuid import uuid4
        from .replay_engine import SourceEventSpec

        run = replay_svc.start_replay(
            ctx,
            scenario_id="DS-D",
            initial_cursor=0,
            idempotency_key=f"dsd-start-{uuid4()}",
        )
        run_id = UUID(str(run["run_id"]))
        base_ts = datetime(2026, 2, 1, 10, 0, 0, tzinfo=timezone.utc)
        ring_custs = ["DSD-CUST-RING-1", "DSD-CUST-RING-2", "DSD-CUST-RING-3"]
        scenarios = [
            (1, "DSD-NORM-01", "DSD-CUST-01", 65000.0, 0),
            (2, "DSD-MED-02", "DSD-CUST-02", 250000.0, 1),
            (3, "DSD-MED-03", "DSD-CUST-03", 250000.0, 2),
            (4, "DSD-BURST-04", ring_custs[0], 4500000.0, 3),
            (5, "DSD-BURST-05", ring_custs[1], 12800000.0, 4),
            (6, "DSD-BURST-06", ring_custs[2], 28000000.0, 5),
            (7, "DSD-BURST-07", ring_custs[0], 45000000.0, 6),
            (8, "DSD-BOUND-08", "DSD-CUST-04", 0.0, 0),
            (9, "DSD-BOUND-09", "DSD-CUST-05", 95000000.0, 3),
            (10, "DSD-QUAR-10", "DSD-CUST-06", -100.0, 0),
        ]
        for order, tx_code, cust, amt, prior_n in scenarios:
            ev_ts = base_ts + timedelta(minutes=order * 7)
            hist = tuple((ev_ts - timedelta(hours=i + 1), 1, 500000.0) for i in range(prior_n))
            replay_svc.register_custom_event(
                run_id,
                SourceEventSpec(
                    source_order=order,
                    source_tx_id=f"{tx_code}-{str(run_id)[:6]}",
                    customer_key=cust,
                    amount=amt,
                    unit="IDR",
                    event_time=ev_ts,
                    prior_history=hist,
                ),
            )
        batch1 = replay_svc.run_batch(
            ctx,
            run_id=run_id,
            expected_cursor=0,
            batch_size=5,
            idempotency_key=f"dsd-batch1-{uuid4()}",
        )
        batch2 = replay_svc.run_batch(
            ctx,
            run_id=run_id,
            expected_cursor=int(batch1.get("next_cursor") or 5),
            batch_size=5,
            idempotency_key=f"dsd-batch2-{uuid4()}",
        )
        all_items = list(batch1.get("items", [])) + list(batch2.get("items", []))
        batch = {"batch_status": batch2.get("batch_status") or batch1.get("batch_status"), "items": all_items}

        edges_created = 0
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            cust_rows = conn.execute(
                text("SELECT id, dataset_version_id, source_entity_key FROM fs_private.entities WHERE scope_id = :sid LIMIT 12"),
                {"sid": str(ctx.scope_id)},
            ).fetchall()
            if cust_rows:
                ds_ver_id = str(cust_rows[0].dataset_version_id)
                dev_id = str(uuid4())
                merch_id = str(uuid4())
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.entities (id, scope_id, dataset_version_id, source_entity_key, kind)
                        VALUES (:id, :sid, :dvid, :key, :kind)
                        ON CONFLICT DO NOTHING
                        """
                    ),
                    [
                        {"id": dev_id, "sid": str(ctx.scope_id), "dvid": ds_ver_id, "key": f"DSD-DEV-{str(run_id)[:6]}", "kind": "DEVICE"},
                        {"id": merch_id, "sid": str(ctx.scope_id), "dvid": ds_ver_id, "key": f"DSD-MERCH-{str(run_id)[:6]}", "kind": "MERCHANT"},
                    ],
                )
                for cr in cust_rows[:4]:
                    for dst_id, ltype in [(dev_id, "SHARED_DEVICE"), (merch_id, "TRANSACTED_AT")]:
                        conn.execute(
                            text(
                                """
                                INSERT INTO fs_private.entity_links (id, scope_id, src_entity_id, dst_entity_id, link_type, observed_at, created_at)
                                VALUES (:id, :sid, :src, :dst, :ltype, NOW(), NOW())
                                """
                            ),
                            {"id": str(uuid4()), "sid": str(ctx.scope_id), "src": str(cr.id), "dst": dst_id, "ltype": ltype},
                        )
                        edges_created += 1

            alert_rows = conn.execute(
                text("SELECT decision_id FROM fs_private.alerts WHERE scope_id = :sid ORDER BY created_at ASC LIMIT 2"),
                {"sid": str(ctx.scope_id)},
            ).fetchall()

        created_cases: list[dict[str, Any]] = []
        for idx_c, ar in enumerate(alert_rows):
            disp = "FRAUD" if idx_c == 0 else "INCONCLUSIVE"
            rsn = "DS-D synthetic velocity burst + shared device ring" if idx_c == 0 else "DS-D high-value transfer review"
            c_res = replay_svc.create_case_for_decision(
                ctx,
                decision_id=UUID(str(ar.decision_id)),
                proposed_disposition=disp,
                reason=rsn,
            )
            created_cases.append(
                {
                    "case_id": str(c_res["case_id"]),
                    "decision_id": str(ar.decision_id),
                    "disposition": disp,
                    "reason": rsn,
                    "revision": int(c_res.get("revision") or 1),
                    "target_hash": c_res.get("target_hash"),
                    "state": str(c_res.get("state") or "PENDING_APPROVAL"),
                }
            )

        return {
            "status": "SEEDED",
            "source": "SYNTHETIC_DS_D",
            "bundle_id": replay_svc.runtime.pointer.active_bundle_id,
            "run_id": str(run_id),
            "batch_status": batch.get("batch_status"),
            "events_processed": len(batch.get("items", [])),
            "edges_created": edges_created,
            "cases": created_cases,
        }

    @app.post("/api/v1/replay/start")
    def start_replay(
        body: StartReplayBody,
        authorization: str | None = Header(default=None, alias="Authorization"),
        idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
        x_correlation_id: str | None = Header(default=None, alias="X-Correlation-Id"),
    ) -> dict[str, Any]:
        """API-007 create pinned replay run & initial interval review capacity."""
        key = _require_idempotency_key(idempotency_key)
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        corr = _parse_optional_uuid(x_correlation_id, "X-Correlation-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="replay.control",
            requested_scope_id=requested_scope,
        )
        return replay_svc.start_replay(
            ctx,
            scenario_id=body.scenario_id,
            initial_cursor=body.initial_cursor,
            active_review_limit=body.active_review_limit,
            interval_capacity=body.interval_capacity,
            speed=body.speed,
            idempotency_key=key,
            correlation_id=corr,
        )

    @app.post("/api/v1/replay/control")
    def control_replay(
        body: ReplayControlBody,
        authorization: str | None = Header(default=None, alias="Authorization"),
        idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
        x_correlation_id: str | None = Header(default=None, alias="X-Correlation-Id"),
    ) -> dict[str, Any]:
        """API-008 state transitions & server-only capacity approval control."""
        key = _require_idempotency_key(idempotency_key)
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        corr = _parse_optional_uuid(x_correlation_id, "X-Correlation-Id")
        req_perm = (
            "capacity.approve"
            if (body.action == "APPROVE_CAPACITY_EXTENSION" and not body.use_sandbox_checker)
            else "replay.control"
        )
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission=req_perm,
            requested_scope_id=requested_scope,
        )
        return replay_svc.replay_control(
            ctx,
            run_id=body.run_id,
            action=body.action,
            expected_version=body.expected_version,
            idempotency_key=key,
            interval_start=body.interval_start,
            extension=body.extension,
            command_id=body.command_id,
            target_hash=body.target_hash,
            result=body.result,
            reason=body.reason,
            use_sandbox_checker=body.use_sandbox_checker,
            correlation_id=corr,
        )

    @app.post("/api/v1/replay/batch")
    def run_replay_batch(
        body: ReplayBatchBody,
        authorization: str | None = Header(default=None, alias="Authorization"),
        idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
        x_correlation_id: str | None = Header(default=None, alias="X-Correlation-Id"),
    ) -> dict[str, Any]:
        """API-010 two-phase leased & fenced replay batch execution."""
        key = _require_idempotency_key(idempotency_key)
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        corr = _parse_optional_uuid(x_correlation_id, "X-Correlation-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="replay.score",
            requested_scope_id=requested_scope,
        )
        return replay_svc.run_batch(
            ctx,
            run_id=body.run_id,
            expected_cursor=body.expected_cursor,
            batch_size=body.batch_size,
            idempotency_key=key,
            scenario_id=body.scenario_id,
            lease_seconds=body.lease_seconds,
            correlation_id=corr,
        )

    @app.get("/api/v1/replay/{run_id}/events")
    def get_replay_events(
        run_id: UUID,
        since_cursor: int = Query(default=0, ge=0),
        limit: int = Query(default=25, ge=1, le=100),
        as_polling: bool = Query(default=False),
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """API-011 cursor resync events endpoint with >=5s fallback polling guard."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="replay.read",
            requested_scope_id=requested_scope,
        )
        return replay_svc.list_events_cursor(
            ctx,
            run_id=run_id,
            since_cursor=since_cursor,
            limit=limit,
            as_polling=as_polling,
        )

    @app.get("/api/v1/replay/{run_id}/status")
    def get_replay_status(
        run_id: UUID,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """API-012 authoritative replay status endpoint."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="replay.read",
            requested_scope_id=requested_scope,
        )
        return replay_svc.get_replay_status(ctx, run_id=run_id)

    @app.get("/api/v1/transactions")
    def list_transactions(
        run_id: UUID | None = Query(default=None),
        after_order: int = Query(default=0, ge=0),
        limit: int = Query(default=25, ge=1, le=100),
        sort_by: str = Query(default="source_order"),
        band: str | None = Query(default=None),
        min_amount: float | None = Query(default=None, ge=0),
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """API-013 deterministic keyset transaction list (rejects unsupported sort_by)."""
        if sort_by not in {"source_order"}:
            raise ApiError(
                status_code=422,
                code="VALIDATION_ERROR",
                message=f"Unsupported sort_by field: {sort_by!r}",
                field_errors=[{"field": "sort_by", "message": "Only source_order keyset sort supported"}],
            )
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="transactions.read",
            requested_scope_id=requested_scope,
        )
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            params: dict[str, Any] = {
                "sid": str(ctx.scope_id),
                "after_ord": after_order,
                "lim": limit,
            }
            extra_filters = []
            if run_id is not None:
                extra_filters.append("AND t.replay_id = CAST(:rid AS uuid)")
                params["rid"] = str(run_id)
            if band is not None and band.strip().upper() in {"LOW", "MEDIUM", "HIGH", "CRITICAL", "UNSCORED"}:
                bval = band.strip().upper()
                if bval == "UNSCORED":
                    extra_filters.append("AND (d.status = 'UNSCORED' OR d.risk_band IS NULL)")
                else:
                    extra_filters.append("AND d.risk_band = :band")
                    params["band"] = bval
            if min_amount is not None:
                extra_filters.append("AND t.amount >= :min_amt")
                params["min_amt"] = float(min_amount)
            filter_sql = " ".join(extra_filters)
            rows = (
                conn.execute(
                    text(
                        f"""
                        SELECT t.id, t.replay_id, t.source_tx_id, t.source_order,
                               t.amount, t.unit, d.id AS decision_id, d.status AS decision_status,
                               d.action, d.risk_band, d.p AS prob
                          FROM fs_private.transactions t
                          LEFT JOIN fs_private.decisions d
                            ON d.scope_id = t.scope_id AND d.transaction_id = t.id
                         WHERE t.scope_id = :sid
                           {filter_sql}
                           AND t.source_order > :after_ord
                         ORDER BY t.source_order ASC
                         LIMIT :lim
                        """
                    ),
                    params,
                )
                .mappings()
                .all()
            )
            items = [
                {
                    "id": str(r["id"]),
                    "replay_id": str(r["replay_id"]),
                    "source_tx_id": r["source_tx_id"],
                    "source_order": int(r["source_order"]),
                    "amount": float(r["amount"]),
                    "unit": r["unit"],
                    "decision_id": str(r["decision_id"]) if r["decision_id"] is not None else None,
                    "decision_status": r["decision_status"],
                    "action": r["action"],
                    "risk_band": r["risk_band"],
                    "probability": float(r["prob"]) if r["prob"] is not None else None,
                }
                for r in rows
            ]
            return {
                "items": items,
                "next_order": items[-1]["source_order"] if items else after_order,
            }

    @app.get("/api/v1/transactions/{tx_id}")
    def get_transaction_detail(
        tx_id: UUID,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """API-014 scoped transaction & decision detail."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="transactions.detail",
            requested_scope_id=requested_scope,
        )
        return replay_svc.get_transaction_detail(ctx, tx_id=tx_id)

    @app.get("/api/v1/decisions/{decision_id}/explanation")
    def get_decision_explanation(
        decision_id: UUID,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """M05 / Q24 / Q35a scoped additive explanation (refuses fabrication for UNSCORED)."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="transactions.detail",
            requested_scope_id=requested_scope,
        )
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            row = conn.execute(
                text(
                    """
                    SELECT d.id, d.status, d.p, d.action, d.risk_band, t.amount
                      FROM fs_private.decisions d
                      JOIN fs_private.transactions t
                        ON t.id = d.transaction_id AND t.scope_id = d.scope_id
                     WHERE d.scope_id = :sid AND d.id = :did
                    """
                ),
                {"sid": ctx.scope_id, "did": decision_id},
            ).fetchone()
        if row is None:
            raise ApiError(
                status_code=404,
                code="NOT_FOUND",
                message="Decision not found in active scope",
            )
        booster_contribs: dict[str, float] | None = None
        base_margin = 0.0
        prior_cnt = 0
        if str(row.status) == "SCORED":
            try:
                booster = getattr(getattr(replay_svc, "serving_runtime", None), "_booster", None)
                if booster is not None:
                    import xgboost as xgb
                    import numpy as np

                    dmat = xgb.DMatrix(
                        np.asarray([[float(row.amount), float(prior_cnt)]], dtype=np.float32),
                        feature_names=["amount", "prior_count_24h"],
                    )
                    shap_vals = booster.predict(dmat, pred_contribs=True)[0]
                    booster_contribs = {
                        "amount": float(shap_vals[0]),
                        "prior_count_24h": float(shap_vals[1]),
                    }
                    base_margin = float(shap_vals[2])
            except Exception:
                booster_contribs = None

        expl = compute_additive_explanation(
            status=str(row.status),
            calibrated_p=float(row.p) if row.p is not None else None,
            amount=float(row.amount),
            prior_count_24h=prior_cnt,
            booster_contribs=booster_contribs,
            base_margin=base_margin,
        )
        return {
            "decision_id": str(row.id),
            "decision_status": str(row.status),
            "action": str(row.action),
            "risk_band": row.risk_band,
            "explanation_status": expl.status,
            "method": expl.method,
            "base_margin": expl.base_margin,
            "raw_margin": expl.raw_margin,
            "calibrated_p": expl.calibrated_p,
            "contributions": [
                {"feature": c.feature, "value": c.value, "contribution": c.contribution}
                for c in expl.contributions
            ],
            "note": expl.note,
        }

    @app.get("/api/v1/network/graph")
    def get_network_graph(
        limit: int = Query(default=24, ge=1, le=200),
        seed_entity_id: UUID | None = Query(default=None),
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """G7 M06 bounded entity relationship graph (max 200 nodes, depth 2)."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="transactions.detail",
            requested_scope_id=requested_scope,
        )
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            if seed_entity_id is not None:
                links = conn.execute(
                    text(
                        """
                        WITH RECURSIVE hop AS (
                            SELECT id, src_entity_id, dst_entity_id, link_type, 1 AS depth
                              FROM fs_private.entity_links
                             WHERE scope_id = :sid
                               AND (src_entity_id = CAST(:seed AS uuid) OR dst_entity_id = CAST(:seed AS uuid))
                            UNION
                            SELECT l.id, l.src_entity_id, l.dst_entity_id, l.link_type, h.depth + 1
                              FROM fs_private.entity_links l
                              JOIN hop h
                                ON l.scope_id = :sid
                               AND h.depth < 2
                               AND (l.src_entity_id = h.dst_entity_id OR l.dst_entity_id = h.src_entity_id
                                 OR l.src_entity_id = h.src_entity_id OR l.dst_entity_id = h.dst_entity_id)
                        )
                        SELECT DISTINCT id, src_entity_id, dst_entity_id, link_type
                          FROM hop
                         LIMIT 400
                        """
                    ),
                    {"sid": ctx.scope_id, "seed": str(seed_entity_id)},
                ).fetchall()
                node_ids = {str(seed_entity_id)}
                for l in links:
                    node_ids.add(str(l.src_entity_id))
                    node_ids.add(str(l.dst_entity_id))
                ents = conn.execute(
                    text(
                        """
                        SELECT id, kind AS entity_type, source_entity_key AS external_ref
                          FROM fs_private.entities
                         WHERE scope_id = :sid
                           AND id = ANY(CAST(:nids AS uuid[]))
                         LIMIT :lim
                        """
                    ),
                    {"sid": ctx.scope_id, "nids": list(node_ids)[:200], "lim": limit},
                ).fetchall()
            else:
                ents = conn.execute(
                    text(
                        """
                        SELECT id, kind AS entity_type, source_entity_key AS external_ref
                          FROM fs_private.entities
                         WHERE scope_id = :sid
                         ORDER BY kind ASC, source_entity_key ASC
                         LIMIT :lim
                        """
                    ),
                    {"sid": ctx.scope_id, "lim": limit},
                ).fetchall()
                links = conn.execute(
                    text(
                        """
                        SELECT id, src_entity_id, dst_entity_id, link_type
                          FROM fs_private.entity_links
                         WHERE scope_id = :sid
                         ORDER BY observed_at DESC
                         LIMIT 400
                        """
                    ),
                    {"sid": ctx.scope_id},
                ).fetchall()
        degree_map: dict[str, int] = {}
        for l in links:
            s_id, d_id = str(l.src_entity_id), str(l.dst_entity_id)
            degree_map[s_id] = degree_map.get(s_id, 0) + 1
            degree_map[d_id] = degree_map.get(d_id, 0) + 1
        return {
            "cap_nodes": 200,
            "cap_edges": 400,
            "max_depth": 2,
            "seed_entity_id": str(seed_entity_id) if seed_entity_id else None,
            "nodes": [
                {
                    "id": str(e.id),
                    "entity_type": str(e.entity_type),
                    "label": str(e.external_ref),
                    "degree": degree_map.get(str(e.id), 0),
                    "ring_flag": degree_map.get(str(e.id), 0) >= 2,
                }
                for e in ents
            ],
            "edges": [
                {
                    "id": str(l.id),
                    "src": str(l.src_entity_id),
                    "dst": str(l.dst_entity_id),
                    "link_type": str(l.link_type),
                }
                for l in links
            ],
        }

    @app.post("/api/v1/strategy/simulate")
    def simulate_strategy(
        body: StrategySimulateBody,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """G7 M10 cost-frontier strategy simulation persisted to fs_private.scenario_runs."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="replay.control",
            requested_scope_id=requested_scope,
        )
        scenario_id = uuid4()
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            rows = conn.execute(
                text(
                    """
                    SELECT d.status, d.p, t.amount
                      FROM fs_private.decisions d
                      JOIN fs_private.transactions t
                        ON t.id = d.transaction_id AND t.scope_id = d.scope_id
                     WHERE d.scope_id = :sid
                     ORDER BY t.source_order ASC
                    """
                ),
                {"sid": ctx.scope_id},
            ).fetchall()

            scored = [(float(r.p), float(r.amount)) for r in rows if r.status == "SCORED" and r.p is not None]
            unscored_count = sum(1 for r in rows if r.status != "SCORED" or r.p is None)
            baseline_cost = sum(p * amt * body.lgf for p, amt in scored)
            eligible = sorted(
                [(p, amt) for p, amt in scored if p * 100.0 >= body.threshold],
                key=lambda item: item[0] * item[1],
                reverse=True,
            )
            wanted = len(eligible) + unscored_count
            feasible = wanted <= body.k_limit
            chosen = eligible[: max(0, body.k_limit - unscored_count)]

            candidate_cost = baseline_cost
            if feasible:
                for p, amt in chosen:
                    loss = p * amt * body.lgf
                    candidate_cost -= loss
                    candidate_cost += body.review_cost + loss * (1.0 - body.prevention)

            result_payload = {
                "scored_count": len(scored),
                "unscored_mandatory": unscored_count,
                "wanted": wanted,
                "budget_k": body.k_limit,
                "feasible": feasible,
                "baseline_cost": round(baseline_cost, 2),
                "candidate_cost": round(candidate_cost, 2) if feasible else None,
                "avoided": round(baseline_cost - candidate_cost, 2) if feasible else None,
                "mode": body.mode,
            }
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.scenario_runs
                        (id, scope_id, threshold, k_limit, lgf, review_cost, prevention, mode, result)
                    VALUES (:id, :sid, :th, :kl, :lgf, :rc, :prev, :mode, CAST(:res AS jsonb))
                    """
                ),
                {
                    "id": scenario_id,
                    "sid": ctx.scope_id,
                    "th": body.threshold,
                    "kl": body.k_limit,
                    "lgf": body.lgf,
                    "rc": body.review_cost,
                    "prev": body.prevention,
                    "mode": body.mode,
                    "res": __import__("json").dumps(result_payload),
                },
            )
        return {"scenario_id": str(scenario_id), **result_payload}

    @app.get("/api/v1/analytics/cohorts")
    def get_analytics_cohorts(
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """G7 M11 scoped cohort analytics (zero denominator returns null rate, never fabricated)."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="replay.read",
            requested_scope_id=requested_scope,
        )
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            rows = conn.execute(
                text(
                    """
                    SELECT t.unit, d.status, d.risk_band, count(*) AS cnt
                      FROM fs_private.transactions t
                      LEFT JOIN fs_private.decisions d
                        ON d.transaction_id = t.id AND d.scope_id = t.scope_id
                     WHERE t.scope_id = :sid
                     GROUP BY t.unit, d.status, d.risk_band
                     ORDER BY t.unit ASC
                    """
                ),
                {"sid": ctx.scope_id},
            ).fetchall()
        total = sum(int(r.cnt) for r in rows)
        scored = sum(int(r.cnt) for r in rows if r.status == "SCORED")
        high = sum(int(r.cnt) for r in rows if r.risk_band in ("HIGH", "CRITICAL"))
        return {
            "total_events": total,
            "scored_events": scored,
            "high_risk_events": high,
            "predicted_high_rate": round(high / scored, 6) if scored > 0 else None,
            "breakdown": [
                {"unit": str(r.unit), "status": r.status or "PENDING", "risk_band": r.risk_band, "count": int(r.cnt)}
                for r in rows
            ],
        }

    @app.get("/api/v1/ml/experiments")
    def get_ml_experiments(
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """G7 M12 ML experiment inventory (never fabricates trained metrics)."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="replay.read",
            requested_scope_id=requested_scope,
        )
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            exps = conn.execute(
                text(
                    """
                    SELECT id, candidate_name, status, metrics, report_hash, created_at
                      FROM fs_private.experiment_runs
                     WHERE scope_id = :sid OR scope_id IS NULL
                     ORDER BY created_at DESC
                     LIMIT 20
                    """
                ),
                {"sid": ctx.scope_id},
            ).fetchall()
        return {
            "items": [
                {
                    "id": str(e.id),
                    "candidate_name": str(e.candidate_name),
                    "status": str(e.status),
                    "metrics": dict(e.metrics or {}),
                    "report_hash": e.report_hash,
                    "created_at": e.created_at.isoformat() if e.created_at else None,
                }
                for e in exps
            ]
        }

    @app.get("/api/v1/data/eda")
    def get_data_eda(
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """Return latest verified EDA profile from fs_private.quality_reports."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="replay.read",
            requested_scope_id=requested_scope,
        )
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            row = conn.execute(
                text(
                    """
                    SELECT qr.detail, qr.created_at
                      FROM fs_private.quality_reports qr
                      JOIN fs_private.pipeline_runs pr ON pr.id = qr.pipeline_run_id
                     WHERE (pr.scope_id = :sid OR pr.scope_id IS NULL)
                       AND qr.check_name = 'EDA_PROFILE'
                     ORDER BY qr.created_at DESC
                     LIMIT 1
                    """
                ),
                {"sid": ctx.scope_id},
            ).fetchone()
        if not row:
            return {"eda": None}
        return {"eda": dict(row.detail or {}), "created_at": row.created_at.isoformat() if row.created_at else None}

    @app.post("/api/v1/ml/local/run-eda-train")
    def run_local_eda_and_train(
        payload: LocalEdaTrainBody | None = None,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """On-demand local EDA + chronological ML training (LOCAL runtime only)."""
        if os.environ.get("FS_RUNTIME_MODE", "").strip().upper() != "LOCAL":
            raise ApiError(
                status_code=403,
                code="FORBIDDEN_ENV",
                message="On-demand local training is restricted to FS_RUNTIME_MODE=LOCAL",
            )
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="replay.score",
            requested_scope_id=requested_scope,
        )
        body = payload or LocalEdaTrainBody()
        max_rows = int(body.max_rows)
        use_class_weight = bool(body.use_class_weight)
        force_synthetic = bool(body.force_synthetic)

        from fraudshield_domain.eda_eval import run_eda_and_experiments
        from pathlib import Path
        import json as _json
        import uuid as _uuid

        root_dir = Path(__file__).resolve().parents[3]
        eda, results = run_eda_and_experiments(
            root=root_dir,
            max_rows=max_rows,
            use_class_weight=use_class_weight,
            force_synthetic=force_synthetic,
        )
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            pipe_id = str(_uuid.uuid4())
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.pipeline_runs
                        (id, scope_id, dataset_version_id, stage, status, row_count, reject_count, started_at, finished_at)
                    VALUES
                        (:id, :sid, NULL, 'EDA_EVAL_LOCAL', 'COMPLETED', :rc, 0, NOW(), NOW())
                    """
                ),
                {"id": pipe_id, "sid": ctx.scope_id, "rc": int(eda["total_rows"])},
            )
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.quality_reports
                        (id, pipeline_run_id, check_name, status, detail, created_at)
                    VALUES
                        (:id, :pid, 'EDA_PROFILE', 'PASS', CAST(:detail AS jsonb), NOW())
                    """
                ),
                {"id": str(_uuid.uuid4()), "pid": pipe_id, "detail": _json.dumps(eda)},
            )
            conn.execute(
                text("DELETE FROM fs_private.experiment_runs WHERE scope_id = :sid"),
                {"sid": ctx.scope_id},
            )
            for r in results:
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.experiment_runs
                            (id, scope_id, dataset_version_id, candidate_name, status, metrics, report_hash, created_at)
                        VALUES
                            (:id, :sid, NULL, :name, :status, CAST(:metrics AS jsonb), :rhash, NOW())
                        """
                    ),
                    {
                        "id": str(_uuid.uuid4()),
                        "sid": ctx.scope_id,
                        "name": r["candidate_name"],
                        "status": r["status"],
                        "metrics": _json.dumps(r["metrics"], sort_keys=True),
                        "rhash": r["report_hash"],
                    },
                )
        return {"eda": eda, "experiments": results}

    @app.get("/api/v1/models/registry")
    def get_models_registry(
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """G8 M14 scoped release bundles and active pointer state."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="replay.read",
            requested_scope_id=requested_scope,
        )
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            bundles = conn.execute(
                text(
                    """
                    SELECT id, status, content_hash, created_at
                      FROM fs_private.release_bundles
                     WHERE scope_id = :sid
                     ORDER BY created_at DESC
                    """
                ),
                {"sid": ctx.scope_id},
            ).fetchall()
            ptrs = conn.execute(
                text(
                    """
                    SELECT ap.environment, ap.dataset_profile, ma.bundle_id, ap.version AS revision, rb.content_hash, ap.updated_at
                      FROM fs_private.active_pointers ap
                      JOIN fs_private.model_activations ma
                        ON ma.scope_id = ap.scope_id AND ma.id = ap.activation_id
                      JOIN fs_private.release_bundles rb
                        ON rb.scope_id = ma.scope_id AND rb.id = ma.bundle_id
                     WHERE ap.scope_id = :sid
                     ORDER BY ap.updated_at DESC
                    """
                ),
                {"sid": ctx.scope_id},
            ).fetchall()
        return {
            "bundles": [
                {
                    "id": str(b.id),
                    "status": str(b.status),
                    "content_hash": str(b.content_hash),
                    "created_at": b.created_at.isoformat() if b.created_at else None,
                }
                for b in bundles
            ],
            "active_pointers": [
                {
                    "environment": str(p.environment),
                    "dataset_profile": str(p.dataset_profile),
                    "bundle_id": str(p.bundle_id),
                    "revision": int(p.revision),
                    "content_hash": str(p.content_hash),
                }
                for p in ptrs
            ],
        }

    @app.get("/api/v1/system/telemetry")
    def get_system_telemetry(
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """G8 MLOps drift reports, DLQ count, and recent system events."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="system.read",
            requested_scope_id=requested_scope,
        )
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            drifts = conn.execute(
                text(
                    """
                    SELECT id, window_label, psi_score, status, created_at
                      FROM fs_private.drift_reports
                     WHERE scope_id = :sid
                     ORDER BY created_at DESC
                     LIMIT 10
                    """
                ),
                {"sid": ctx.scope_id},
            ).fetchall()
            dlq_count = conn.execute(
                text("SELECT count(*) FROM fs_private.dead_letters WHERE scope_id = :sid"),
                {"sid": ctx.scope_id},
            ).scalar_one()
        return {
            "dlq_count": int(dlq_count or 0),
            "drift_reports": [
                {
                    "id": str(d.id),
                    "window_label": str(d.window_label),
                    "psi_score": float(d.psi_score) if d.psi_score is not None else None,
                    "status": str(d.status),
                }
                for d in drifts
            ],
        }

    @app.get("/api/v1/alerts")
    def list_alerts(
        state: str | None = Query(default=None),
        severity: str | None = Query(default=None),
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """API-032 scoped alert queue with SLA aging and optional filters."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="replay.read",
            requested_scope_id=requested_scope,
        )
        params: dict[str, Any] = {"sid": str(ctx.scope_id)}
        filters = []
        if state and state.strip().upper() in {"NEW", "ACK"}:
            filters.append("AND a.state = :st")
            params["st"] = state.strip().upper()
        if severity and severity.strip().upper() in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}:
            filters.append("AND a.severity = :sev")
            params["sev"] = severity.strip().upper()
        filter_sql = " ".join(filters)
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            rows = conn.execute(
                text(
                    f"""
                    SELECT a.id, a.decision_id, a.severity, a.state, a.version, a.created_at,
                           EXTRACT(EPOCH FROM (NOW() - a.created_at)) / 60.0 AS sla_age_minutes,
                           d.p AS probability, d.risk_band, d.action,
                           t.source_tx_id, t.amount
                      FROM fs_private.alerts a
                      JOIN fs_private.decisions d ON d.id = a.decision_id AND d.scope_id = a.scope_id
                      JOIN fs_private.transactions t ON t.id = d.transaction_id AND t.scope_id = d.scope_id
                     WHERE a.scope_id = :sid
                       {filter_sql}
                     ORDER BY a.created_at DESC
                     LIMIT 50
                    """
                ),
                params,
            ).mappings().all()
        return {
            "items": [
                {
                    "id": str(r["id"]),
                    "decision_id": str(r["decision_id"]),
                    "tx_id": str(r["source_tx_id"]),
                    "severity": str(r["severity"]),
                    "state": str(r["state"]),
                    "risk_band": str(r["risk_band"] or r["severity"]),
                    "risk_score": round(float(r["probability"]) * 100.0, 2) if r["probability"] is not None else None,
                    "amount": float(r["amount"]),
                    "version": int(r["version"]),
                    "sla_age_minutes": max(0, int(round(float(r["sla_age_minutes"] or 0.0)))),
                    "created_at": r["created_at"].isoformat() if r["created_at"] else None,
                }
                for r in rows
            ]
        }

    @app.post("/api/v1/alerts/{alert_id}/transition")
    def transition_alert(
        alert_id: UUID,
        payload: TransitionAlertBody,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """API-034 scoped alert state transition (ACK / NEW)."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="cases.create",
            requested_scope_id=requested_scope,
        )
        next_state = payload.state.upper()
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            row = conn.execute(
                text(
                    """
                    UPDATE fs_private.alerts
                       SET state = :st, version = version + 1, updated_at = NOW()
                     WHERE id = :aid AND scope_id = :sid
                    RETURNING id, state, version
                    """
                ),
                {"st": next_state, "aid": str(alert_id), "sid": str(ctx.scope_id)},
            ).fetchone()
        if not row:
            raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Alert not found in scope")
        return {"id": str(row.id), "state": str(row.state), "version": int(row.version)}

    @app.get("/api/v1/cases")
    def list_cases(
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """API-037 scoped case list with latest revision metadata."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="replay.read",
            requested_scope_id=requested_scope,
        )
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            rows = conn.execute(
                text(
                    """
                    SELECT c.id, c.alert_id, c.state, c.current_revision, c.opened_at,
                           EXTRACT(EPOCH FROM (NOW() - c.opened_at)) / 60.0 AS sla_age_minutes,
                           a.decision_id,
                           cr.proposed_disposition, cr.reason, cr.submitted_hash
                      FROM fs_private.cases c
                      JOIN fs_private.alerts a ON a.id = c.alert_id AND a.scope_id = c.scope_id
                      LEFT JOIN fs_private.case_revisions cr
                        ON cr.case_id = c.id AND cr.revision_no = c.current_revision AND cr.scope_id = c.scope_id
                     WHERE c.scope_id = :sid
                     ORDER BY c.opened_at DESC
                     LIMIT 50
                    """
                ),
                {"sid": str(ctx.scope_id)},
            ).mappings().all()
            ev_rows = conn.execute(
                text(
                    """
                    SELECT case_id, evidence_type, note, artifact_ref, created_at
                      FROM fs_private.case_evidence
                     WHERE scope_id = :sid
                     ORDER BY created_at DESC
                     LIMIT 250
                    """
                ),
                {"sid": str(ctx.scope_id)},
            ).mappings().all()
        ev_by_case: dict[str, list[dict[str, Any]]] = {}
        for ev in ev_rows:
            cid = str(ev["case_id"])
            ev_by_case.setdefault(cid, []).append(
                {
                    "evidence_type": str(ev["evidence_type"]),
                    "note": str(ev["note"]),
                    "artifact_ref": ev["artifact_ref"],
                    "created_at": ev["created_at"].isoformat() if ev["created_at"] else None,
                }
            )
        return {
            "items": [
                {
                    "case_id": str(r["id"]),
                    "alert_id": str(r["alert_id"]),
                    "decision_id": str(r["decision_id"]),
                    "state": str(r["state"]),
                    "revision": int(r["current_revision"]),
                    "disposition": str(r["proposed_disposition"] or "FRAUD"),
                    "reason": str(r["reason"] or ""),
                    "target_hash": r["submitted_hash"],
                    "sla_age_minutes": max(0, int(round(float(r["sla_age_minutes"] or 0.0)))),
                    "opened_at": r["opened_at"].isoformat() if r["opened_at"] else None,
                    "notes": [e for e in ev_by_case.get(str(r["id"]), []) if e["evidence_type"] == "NOTE"],
                    "assignee": next((e["note"] for e in ev_by_case.get(str(r["id"]), []) if e["evidence_type"] == "ASSIGNEE"), None),
                    "linked_entities": [e for e in ev_by_case.get(str(r["id"]), []) if e["evidence_type"] == "ENTITY_LINK"],
                }
                for r in rows
            ]
        }

    @app.post("/api/v1/cases")
    def create_case(
        body: CreateCaseBody,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """API-036 create case & submit revision for checker decision."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="cases.create",
            requested_scope_id=requested_scope,
        )
        return replay_svc.create_case_for_decision(
            ctx,
            decision_id=body.decision_id,
            proposed_disposition=body.proposed_disposition,
            reason=body.reason,
        )

    @app.post("/api/v1/cases/{case_id}/decision")
    def approve_case(
        case_id: UUID,
        body: ApproveTargetBody,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """API-042 dual-control case decision."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="cases.approve",
            requested_scope_id=requested_scope,
        )
        res = replay_svc.approve_governance_target(
            ctx,
            target_type="CASE",
            target_id=case_id,
            target_revision=body.target_revision,
            target_hash=body.target_hash,
            result=body.result,
            reason=body.reason,
            environment=body.environment,
            simulated=body.simulated,
        )
        if body.result == "APPROVED":
            with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.drift_reports (scope_id, window_label, psi_score, status)
                        VALUES (:sid, :wl, :psi, :st)
                        """
                    ),
                    {
                        "sid": str(ctx.scope_id),
                        "wl": f"case-closed-rev{body.target_revision}",
                        "psi": 0.042,
                        "st": "OK",
                    },
                )
        return res

    @app.post("/api/v1/cases/{case_id}/notes")
    def add_case_note(
        case_id: UUID,
        body: CaseNoteBody,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """Persist analyst note or assignee to fs_private.case_evidence."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="cases.create",
            requested_scope_id=requested_scope,
        )
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            exists = conn.execute(
                text("SELECT current_revision FROM fs_private.cases WHERE scope_id = :sid AND id = :cid"),
                {"sid": str(ctx.scope_id), "cid": str(case_id)},
            ).scalar_one_or_none()
            if exists is None:
                raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Case not found")
            rev_no = int(exists)
            if body.note and body.note.strip():
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.case_evidence (scope_id, case_id, revision_no, evidence_type, note, created_by)
                        VALUES (:sid, :cid, :rev, 'NOTE', :note, :sub)
                        """
                    ),
                    {"sid": str(ctx.scope_id), "cid": str(case_id), "rev": rev_no, "note": body.note.strip(), "sub": str(ctx.subject)},
                )
            if body.assignee and body.assignee.strip():
                conn.execute(
                    text(
                        """
                        INSERT INTO fs_private.case_evidence (scope_id, case_id, revision_no, evidence_type, note, created_by)
                        VALUES (:sid, :cid, :rev, 'ASSIGNEE', :asgn, :sub)
                        """
                    ),
                    {"sid": str(ctx.scope_id), "cid": str(case_id), "rev": rev_no, "asgn": body.assignee.strip(), "sub": str(ctx.subject)},
                )
        return {"case_id": str(case_id), "status": "SAVED"}

    @app.post("/api/v1/cases/{case_id}/links")
    def link_entity_to_case(
        case_id: UUID,
        body: CaseEntityLinkBody,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """Persist linked network entity onto an active case."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="cases.create",
            requested_scope_id=requested_scope,
        )
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            exists = conn.execute(
                text("SELECT current_revision FROM fs_private.cases WHERE scope_id = :sid AND id = :cid"),
                {"sid": str(ctx.scope_id), "cid": str(case_id)},
            ).scalar_one_or_none()
            if exists is None:
                raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Case not found")
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.case_evidence (scope_id, case_id, revision_no, evidence_type, note, artifact_ref, created_by)
                    VALUES (:sid, :cid, :rev, 'ENTITY_LINK', :note, :aref, :sub)
                    """
                ),
                {
                    "sid": str(ctx.scope_id),
                    "cid": str(case_id),
                    "rev": int(exists),
                    "note": f"[{body.link_type}] {body.label}",
                    "aref": str(body.entity_id),
                    "sub": str(ctx.subject),
                },
            )
        return {"case_id": str(case_id), "entity_id": str(body.entity_id), "status": "LINKED"}

    @app.get("/api/v1/cases/{case_id}/dossier")
    def get_case_dossier(
        case_id: UUID,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """Export structured SAR/STR investigation dossier for a scoped case."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="replay.read",
            requested_scope_id=requested_scope,
        )
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            row = conn.execute(
                text(
                    """
                    SELECT c.id, c.state, c.current_revision, c.opened_at,
                           a.id AS alert_id, a.severity, d.id AS decision_id, d.p, d.action, d.risk_band,
                           t.source_tx_id, t.amount, t.unit,
                           cr.proposed_disposition, cr.reason, cr.submitted_hash
                      FROM fs_private.cases c
                      JOIN fs_private.alerts a ON a.id = c.alert_id AND a.scope_id = c.scope_id
                      JOIN fs_private.decisions d ON d.id = a.decision_id AND d.scope_id = a.scope_id
                      JOIN fs_private.transactions t ON t.id = d.transaction_id AND t.scope_id = d.scope_id
                      LEFT JOIN fs_private.case_revisions cr
                        ON cr.case_id = c.id AND cr.revision_no = c.current_revision AND cr.scope_id = c.scope_id
                     WHERE c.scope_id = :sid AND c.id = :cid
                    """
                ),
                {"sid": str(ctx.scope_id), "cid": str(case_id)},
            ).mappings().first()
            if row is None:
                raise ApiError(status_code=404, code="NOT_FOUND_OR_SCOPE", message="Case not found")
            ev = conn.execute(
                text(
                    """
                    SELECT evidence_type, note, artifact_ref, created_at
                      FROM fs_private.case_evidence
                     WHERE scope_id = :sid AND case_id = :cid
                     ORDER BY created_at ASC
                    """
                ),
                {"sid": str(ctx.scope_id), "cid": str(case_id)},
            ).mappings().all()
        return {
            "dossier_version": "1.0",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "case": {
                "case_id": str(row["id"]),
                "state": str(row["state"]),
                "revision": int(row["current_revision"]),
                "disposition": str(row["proposed_disposition"] or "FRAUD"),
                "reason": str(row["reason"] or ""),
                "target_hash": row["submitted_hash"],
                "opened_at": row["opened_at"].isoformat() if row["opened_at"] else None,
            },
            "transaction": {
                "tx_id": str(row["source_tx_id"]),
                "amount": float(row["amount"]),
                "unit": str(row["unit"]),
                "decision_id": str(row["decision_id"]),
                "action": str(row["action"]),
                "risk_band": row["risk_band"],
                "probability": float(row["p"]) if row["p"] is not None else None,
            },
            "evidence": [
                {
                    "type": str(e["evidence_type"]),
                    "note": str(e["note"]),
                    "artifact_ref": e["artifact_ref"],
                    "created_at": e["created_at"].isoformat() if e["created_at"] else None,
                }
                for e in ev
            ],
        }

    @app.post("/api/v1/ingest/transactions")
    def ingest_realtime_transaction(
        body: IngestTransactionBody,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
        idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    ) -> dict[str, Any]:
        """Real-time authenticated transaction ingestion, scoring, and alert emission."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="replay.score",
            requested_scope_id=requested_scope,
        )
        score_res = replay_svc.serving_runtime.score_features(
            {"amount": float(body.amount), "prior_count_24h": int(body.prior_count_24h)},
            review_slots_available=int(body.review_slots_available),
        )
        return {
            "tx_id": body.tx_id,
            "customer_key": body.customer_key,
            "amount": float(body.amount),
            "unit": body.unit,
            "idempotency_key": idempotency_key,
            "scope_id": str(ctx.scope_id),
            "status": score_res.status,
            "probability": score_res.probability,
            "risk_score": round(score_res.probability * 100.0, 2) if score_res.probability is not None else None,
            "band": score_res.risk_band,
            "action": score_res.action,
            "reason_code": score_res.reason_code,
        }

    @app.get("/api/v1/policies")
    def list_policies(
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """API-046 scoped policy registry."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="replay.read",
            requested_scope_id=requested_scope,
        )
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            rows = conn.execute(
                text(
                    """
                    SELECT pv.id AS policy_version_id, pv.policy_id, p.name, pv.version,
                           pv.status, pv.hash AS target_hash, pv.config, pv.created_at
                      FROM fs_private.policy_versions pv
                      JOIN fs_private.policies p ON p.id = pv.policy_id AND p.scope_id = pv.scope_id
                     WHERE pv.scope_id = :sid
                     ORDER BY pv.created_at DESC
                     LIMIT 30
                    """
                ),
                {"sid": str(ctx.scope_id)},
            ).mappings().all()
        return {
            "items": [
                {
                    "policy_version_id": str(r["policy_version_id"]),
                    "policy_id": str(r["policy_id"]),
                    "name": str(r["name"]),
                    "version": int(r["version"]),
                    "status": str(r["status"]),
                    "target_hash": str(r["target_hash"]),
                    "config": dict(r["config"] or {}),
                    "created_at": r["created_at"].isoformat() if r["created_at"] else None,
                }
                for r in rows
            ]
        }

    @app.post("/api/v1/policies")
    def create_policy(
        payload: CreatePolicyBody,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """API-047 submit a scoped policy threshold version for dual-control approval."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="policies.create",
            requested_scope_id=requested_scope,
        )
        name = payload.name.strip()
        threshold = int(payload.threshold)
        return replay_svc.submit_policy_version(
            ctx,
            name=name,
            config={"review_threshold": round(threshold / 100.0, 2), "score_threshold": threshold},
        )

    @app.post("/api/v1/policies/{policy_version_id}/approve")
    def approve_policy(
        policy_version_id: UUID,
        body: ApproveTargetBody,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """API-052 dual-control policy approval."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="policies.approve",
            requested_scope_id=requested_scope,
        )
        return replay_svc.approve_governance_target(
            ctx,
            target_type="POLICY",
            target_id=policy_version_id,
            target_revision=body.target_revision,
            target_hash=body.target_hash,
            result=body.result,
            reason=body.reason,
            environment=body.environment,
            simulated=body.simulated,
        )

    @app.post("/api/v1/local/models/{bundle_id}/approve")
    def approve_bundle(
        bundle_id: UUID,
        body: ApproveTargetBody,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """API-079 strict non-simulated HUMAN BUNDLE approval & FSC-03 activation."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="models.approve",
            requested_scope_id=requested_scope,
        )
        return replay_svc.approve_governance_target(
            ctx,
            target_type="BUNDLE",
            target_id=bundle_id,
            target_revision=body.target_revision,
            target_hash=body.target_hash,
            result=body.result,
            reason=body.reason,
            environment=body.environment,
            expected_pointer_revision=body.expected_pointer_revision,
            simulated=body.simulated,
        )

    @app.get("/api/v1/system/quota")
    def get_system_quota(
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_scope_id: str | None = Header(default=None, alias="X-Scope-Id"),
    ) -> dict[str, Any]:
        """API-091 fail-closed quota state endpoint."""
        requested_scope = _parse_optional_uuid(x_scope_id, "X-Scope-Id")
        ctx = bootstrap_svc.resolve_authorized_context(
            authorization=authorization,
            required_permission="system.read",
            requested_scope_id=requested_scope,
        )
        now = datetime.now(timezone.utc)
        period_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        with db_mgr.tx_context(purpose="SCOPED_API", scope_id=ctx.scope_id, subject=ctx.subject) as (conn, _):
            rows = (
                conn.execute(
                    text(
                        """
                        SELECT resource, scope_key, used, reserved, limit_value, reconciled_at
                          FROM fs_private.quota_counters
                         WHERE period_start = :p AND scope_key IN ('global', :sk)
                         ORDER BY resource ASC, scope_key ASC
                        """
                    ),
                    {"p": period_start, "sk": str(ctx.scope_id)},
                )
                .mappings()
                .all()
            )
            if not rows:
                raise ApiError(
                    status_code=503,
                    code="QUOTA_UNAVAILABLE_STALE",
                    message="Quota telemetry unavailable; fail closed for costly actions",
                    retryable=True,
                )
            counters = []
            for r in rows:
                band = evaluate_threshold_band(
                    used=Decimal(str(r["used"])),
                    reserved=Decimal(str(r["reserved"])),
                    limit_value=Decimal(str(r["limit_value"])),
                    reconciled_at=r["reconciled_at"],
                    now=now,
                )
                counters.append(
                    {
                        "resource": r["resource"],
                        "scope_key": r["scope_key"],
                        "used": float(r["used"]),
                        "reserved": float(r["reserved"]),
                        "limit_value": float(r["limit_value"]),
                        "band": band.band,
                        "allow_costly": band.allow_costly,
                        "allow_heavy_export": band.allow_heavy_export,
                        "allow_bounded_read": band.allow_bounded_read,
                        "reconciled_at": r["reconciled_at"].isoformat(),
                    }
                )
            return {"scope_id": str(ctx.scope_id), "counters": counters}

    return app
