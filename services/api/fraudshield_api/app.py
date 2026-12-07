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
            run_filter = ""
            if run_id is not None:
                run_filter = "AND t.replay_id = CAST(:rid AS uuid)"
                params["rid"] = str(run_id)
            rows = (
                conn.execute(
                    text(
                        f"""
                        SELECT t.id, t.replay_id, t.source_tx_id, t.source_order,
                               t.amount, t.unit, d.status AS decision_status, d.action, d.p AS prob
                          FROM fs_private.transactions t
                          LEFT JOIN fs_private.decisions d
                            ON d.scope_id = t.scope_id AND d.transaction_id = t.id
                         WHERE t.scope_id = :sid
                           {run_filter}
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
                    "decision_status": r["decision_status"],
                    "action": r["action"],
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
        expl = compute_additive_explanation(
            status=str(row.status),
            calibrated_p=float(row.p) if row.p is not None else None,
            amount=float(row.amount),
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
        return replay_svc.approve_governance_target(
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
