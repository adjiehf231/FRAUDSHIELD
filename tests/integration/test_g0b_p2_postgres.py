"""G0b P2 integration & security test suite: TC-08 through TC-28 against live Postgres 16 + PostgREST."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
from pathlib import Path
import sys
import threading
from typing import Any, Iterator
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

ROOT = Path(__file__).resolve().parents[2]
for rel in ("packages/domain", "packages/features", "services/api"):
    candidate = str(ROOT / rel)
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from fraudshield_domain import STATUS_SCORED, STATUS_UNSCORED  # noqa: E402
from fraudshield_api.accounting import (  # noqa: E402
    ensure_counter,
    evaluate_threshold_band,
    expire_reservation,
    reserve_quota,
    settle_reservation,
)
from fraudshield_api.app import create_app  # noqa: E402
from fraudshield_api.db import DatabaseManager, LockClass, LockOrderTracker  # noqa: E402
from fraudshield_api.errors import ApiError, LockOrderViolationError  # noqa: E402
from fraudshield_api.notifications import NotificationEnvelope, ScopedNotificationBroker  # noqa: E402
from fraudshield_api.replay_engine import FaultInjector, ReplayAndGovernanceService, SourceEventSpec  # noqa: E402
from fraudshield_api.security import (  # noqa: E402
    BOOTSTRAP_ACTOR_UUID,
    BootstrapAndAuthService,
    OrphanAuthAdapter,
    mint_test_jwt,
)

POSTGRES_API_DSN = "postgresql+psycopg2://fs_api_role:fs_local_api_pw_dev@127.0.0.1:5433/fraudshield_p2"
POSTGRES_MIGRATOR_DSN = "postgresql+psycopg2://fs_migrator:fs_local_migrator_pw_dev@127.0.0.1:5433/fraudshield_p2"
POSTGREST_BASE_URL = "http://127.0.0.1:5434"

ROLE_A_UUID = UUID("10000000-0000-4000-8000-000000000001")
ROLE_R_UUID = UUID("10000000-0000-4000-8000-000000000002")
ROLE_F_UUID = UUID("10000000-0000-4000-8000-000000000003")
ROLE_V_UUID = UUID("10000000-0000-4000-8000-000000000005")


def _auth_headers(subject: UUID, *, is_anonymous: bool = True, secret: str | None = None, scope_id: UUID | None = None, idempotency_key: str | None = None) -> dict[str, str]:
    token = mint_test_jwt(subject=subject, is_anonymous=is_anonymous, secret=secret)
    headers = {"Authorization": f"Bearer {token}"}
    if scope_id is not None:
        headers["X-Scope-Id"] = str(scope_id)
    if idempotency_key is not None:
        headers["Idempotency-Key"] = idempotency_key
    return headers


def _reset_live_state(db: DatabaseManager) -> None:
    """Clean ephemeral demo scopes & volatile global quota/idempotency rows between P2 test modules."""
    with db.tx_context(purpose="SYSTEM_CLEANUP") as (conn, _):
        scope_ids = conn.execute(text("SELECT id FROM fs_private.scopes")).scalars().all()
        conn.execute(
            text("UPDATE fs_private.idempotency_requests SET created_scope_id = NULL WHERE created_scope_id IS NOT NULL")
        )
        conn.execute(text("UPDATE fs_private.feedback_labels SET supersedes = NULL WHERE supersedes IS NOT NULL"))
        for tbl in (
            "audit_logs",
            "dead_letters",
            "events_inbox",
            "events_outbox",
            "active_pointers",
            "model_activations",
            "policy_activations",
            "approvals",
            "case_events",
            "case_revisions",
            "cases",
            "alert_events",
            "alerts",
            "review_slots",
            "rule_executions",
            "decisions",
            "feature_snapshots",
            "feature_state",
            "feedback_labels",
            "transactions",
            "entities",
            "review_capacity",
            "replay_leases",
            "usage_metrics",
            "system_events",
            "quota_reservations",
            "idempotency_requests",
            "replay_runs",
            "release_bundles",
            "risk_rules",
            "policy_versions",
            "policies",
            "role_grants",
            "demo_sessions",
            "quota_counters",
        ):
            conn.execute(text(f"DELETE FROM fs_private.{tbl}"))
        for sid in scope_ids:
            conn.execute(text("DELETE FROM fs_private.profiles WHERE system_scope_id = :sid"), {"sid": str(sid)})
        conn.execute(text("DELETE FROM fs_private.scopes"))
        conn.execute(text("DELETE FROM fs_private.profiles WHERE actor_kind = 'HUMAN'"))


def _promote_scope_and_grant_human(
    db: DatabaseManager,
    *,
    scope_id: UUID,
    actor_id: UUID,
    role_id: UUID,
    granted_by: UUID,
) -> None:
    """Provision a HUMAN profile and explicit scope role grant (used to test IS-07/IS-08 HUMAN checkers)."""
    with db.tx_context(purpose="SYSTEM_CLEANUP", scope_id=scope_id) as (conn, _):
        conn.execute(
            text(
                """
                INSERT INTO fs_private.profiles (
                    subject, actor_kind, auth_subject, system_purpose, system_scope_id, display_name
                ) VALUES (
                    :subj, 'HUMAN', :subj, NULL, NULL, 'Test Reviewer Human'
                ) ON CONFLICT (subject) DO NOTHING
                """
            ),
            {"subj": str(actor_id)},
        )
        conn.execute(
            text(
                """
                INSERT INTO fs_private.role_grants (id, subject, role_id, scope_id, granted_by, expires_at)
                VALUES (:gid, :subj, :rid, :sid, :by_actor, :exp)
                """
            ),
            {
                "gid": str(uuid4()),
                "subj": str(actor_id),
                "rid": str(role_id),
                "sid": str(scope_id),
                "by_actor": str(granted_by),
                "exp": datetime.now(timezone.utc) + timedelta(hours=2),
            },
        )


@pytest.fixture()
def p2_env() -> Iterator[dict[str, Any]]:
    db = DatabaseManager(dsn=POSTGRES_API_DSN, pool_size=24, max_overflow=10)
    _reset_live_state(db)
    orphans = OrphanAuthAdapter(max_backlog=5)
    notifications = ScopedNotificationBroker()
    bootstrap = BootstrapAndAuthService(db, orphan_adapter=orphans, global_session_cap=5)
    replay = ReplayAndGovernanceService(db, notifications=notifications)
    app = create_app(db=db, bootstrap=bootstrap, replay=replay)
    client = TestClient(app, raise_server_exceptions=False)
    try:
        yield {
            "db": db,
            "orphans": orphans,
            "notifications": notifications,
            "bootstrap": bootstrap,
            "replay": replay,
            "app": app,
            "client": client,
        }
    finally:
        client.close()
        _reset_live_state(db)
        db.engine.dispose()


def _create_session_and_start_run(
    client: TestClient,
    *,
    subject: UUID | None = None,
    active_review_limit: int = 5,
    interval_capacity: int = 5,
    initial_cursor: int = 10,
) -> tuple[UUID, UUID, UUID]:
    subj = subject or uuid4()
    resp = client.post(
        "/api/v1/demo/sessions",
        json={"scenario_id": "F-R01"},
        headers=_auth_headers(subj, idempotency_key=f"boot-{subj}"),
    )
    assert resp.status_code == 201, resp.text
    scope_id = UUID(resp.json()["scope_id"])
    start = client.post(
        "/api/v1/replay/start",
        json={
            "scenario_id": "F-R01",
            "initial_cursor": initial_cursor,
            "active_review_limit": active_review_limit,
            "interval_capacity": interval_capacity,
            "speed": 1.0,
        },
        headers=_auth_headers(subj, scope_id=scope_id, idempotency_key=f"start-{subj}"),
    )
    assert start.status_code == 200, start.text
    run_id = UUID(start.json()["run_id"])
    return subj, scope_id, run_id


def test_tc08_bootstrap_idempotency_cap_and_race(p2_env: dict[str, Any]) -> None:
    """TC-08 (F-B01, F-B02): API-005 bootstrap idempotency, fixed D grant, active-owner race, and global cap."""
    client: TestClient = p2_env["client"]
    db: DatabaseManager = p2_env["db"]
    subj = uuid4()

    # Non-anonymous & malformed tokens fail cleanly.
    r_non_anon = client.post(
        "/api/v1/demo/sessions",
        json={"scenario_id": "F-R01"},
        headers=_auth_headers(subj, is_anonymous=False, idempotency_key="k1"),
    )
    assert r_non_anon.status_code == 403
    assert r_non_anon.json()["code"] == "FORBIDDEN"

    # First valid anonymous bootstrap creates atomic scope, D grant, active bundle pointer, and global request ledger.
    r1 = client.post(
        "/api/v1/demo/sessions",
        json={"scenario_id": "F-R01"},
        headers=_auth_headers(subj, idempotency_key="same-boot-key"),
    )
    assert r1.status_code == 201, r1.text
    body1 = r1.json()
    scope_id = UUID(body1["scope_id"])
    assert body1["limits"]["max_batch_size"] == 5
    assert body1["limits"]["max_events_per_session"] == 500
    assert body1["mode"] == "DEMO"

    # Same Idempotency-Key returns identical immutable 201 payload.
    r2 = client.post(
        "/api/v1/demo/sessions",
        json={"scenario_id": "F-R01"},
        headers=_auth_headers(subj, idempotency_key="same-boot-key"),
    )
    assert r2.status_code in {200, 201}
    assert r2.json() == body1

    # Same Idempotency-Key with mismatched payload returns 409 IDEMPOTENCY_CONFLICT.
    r_conflict = client.post(
        "/api/v1/demo/sessions",
        json={"scenario_id": "F-R02"},
        headers=_auth_headers(subj, idempotency_key="same-boot-key"),
    )
    assert r_conflict.status_code == 409
    assert r_conflict.json()["code"] == "IDEMPOTENCY_CONFLICT"

    # Different Idempotency-Key for same owner hits ACTIVE_SESSION_EXISTS.
    r_dup_owner = client.post(
        "/api/v1/demo/sessions",
        json={"scenario_id": "F-R01"},
        headers=_auth_headers(subj, idempotency_key="other-boot-key"),
    )
    assert r_dup_owner.status_code == 409
    assert r_dup_owner.json()["code"] == "ACTIVE_SESSION_EXISTS"

    # Verify DB ledger row: scope_id IS NULL, bootstrap_subject == subj, created_scope_id == scope_id, role == 'D'.
    with db.tx_context(purpose="SYSTEM_CLEANUP", scope_id=scope_id) as (conn, _):
        req_row = (
            conn.execute(
                text(
                    """
                    SELECT scope_id, bootstrap_subject, created_scope_id, status
                      FROM fs_private.idempotency_requests
                     WHERE operation = 'API-005' AND key = 'same-boot-key'
                    """
                )
            )
            .mappings()
            .one()
        )
        assert req_row["scope_id"] is None
        assert UUID(str(req_row["bootstrap_subject"])) == subj
        assert UUID(str(req_row["created_scope_id"])) == scope_id
        assert req_row["status"] == "COMPLETED"

        role_code = conn.execute(
            text(
                """
                SELECT r.code
                  FROM fs_private.role_grants rg
                  JOIN fs_private.roles r ON r.id = rg.role_id
                 WHERE rg.scope_id = :sid AND rg.subject = :subj
                """
            ),
            {"sid": str(scope_id), "subj": str(subj)},
        ).scalar_one()
        assert role_code == "D"

    # F-B02: Concurrent 2-thread race on a fresh subject with two different keys -> 1 wins, 1 loses 409.
    race_subj = uuid4()
    bootstrap: BootstrapAndAuthService = p2_env["bootstrap"]
    results: list[tuple[str, int]] = []
    barrier = threading.Barrier(2)

    def _race_worker(k: str) -> None:
        barrier.wait()
        try:
            code, _ = bootstrap.bootstrap_demo_session(
                authorization=_auth_headers(race_subj)["Authorization"],
                idempotency_key=k,
                scenario_id="F-R01",
            )
            results.append(("OK", code))
        except ApiError as exc:
            results.append((exc.code, exc.status_code))

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_race_worker, "race-k1")
        f2 = pool.submit(_race_worker, "race-k2")
        f1.result()
        f2.result()

    statuses = sorted(s for _, s in results)
    assert statuses == [201, 409], results

    # Global session cap (=5): fill remaining 3 slots, then 6th subject gets 429 RATE_LIMIT.
    for idx in range(3):
        extra = uuid4()
        res = client.post(
            "/api/v1/demo/sessions",
            json={"scenario_id": "F-R01"},
            headers=_auth_headers(extra, idempotency_key=f"cap-{idx}"),
        )
        assert res.status_code == 201, res.text

    overflow_subj = uuid4()
    r_cap = client.post(
        "/api/v1/demo/sessions",
        json={"scenario_id": "F-R01"},
        headers=_auth_headers(overflow_subj, idempotency_key="cap-overflow"),
    )
    assert r_cap.status_code == 429
    assert r_cap.json()["code"] == "RATE_LIMIT"
    # Rejected pre-admission requests must NOT create orphan backlog entries!
    assert p2_env["orphans"].orphan_count() == 0

    # Retrying an active owner 6 times must also NOT pollute orphan backlog (Sec Med/SHOULD-FIX-2).
    for idx in range(6):
        r_dup = client.post(
            "/api/v1/demo/sessions",
            json={"scenario_id": "F-R01"},
            headers=_auth_headers(subj, idempotency_key=f"dup-spam-{idx}"),
        )
        assert r_dup.status_code == 409
    assert p2_env["orphans"].orphan_count() == 0


def test_tc09_bootstrap_precommit_fault_rollback_and_orphan_cleanup(p2_env: dict[str, Any]) -> None:
    """TC-09 (F-B03): Pre-commit crash after provisioning creates zero DB orphan rows and enables safe cleanup."""
    bootstrap: BootstrapAndAuthService = p2_env["bootstrap"]
    orphans: OrphanAuthAdapter = p2_env["orphans"]
    db: DatabaseManager = p2_env["db"]
    subj = uuid4()

    with pytest.raises(ApiError) as exc_info:
        bootstrap.bootstrap_demo_session(
            authorization=_auth_headers(subj)["Authorization"],
            idempotency_key="fault-boot-key",
            scenario_id="F-R01",
            inject_fault_before_commit=True,
        )
    assert exc_info.value.status_code == 503
    assert exc_info.value.code == "BOOTSTRAP_FAILED"
    assert orphans.has_external_user(subj)
    assert orphans.orphan_count() == 1

    # Retrying the same FAILED_TERMINAL Idempotency-Key fails cleanly 503 BOOTSTRAP_FAILED (never 500 UniqueViolation).
    with pytest.raises(ApiError) as retry_exc:
        bootstrap.bootstrap_demo_session(
            authorization=_auth_headers(subj)["Authorization"],
            idempotency_key="fault-boot-key",
            scenario_id="F-R01",
        )
    assert retry_exc.value.status_code == 503
    assert retry_exc.value.code == "BOOTSTRAP_FAILED"

    # Verify zero operational orphan state in Postgres after rolled-back commit.
    with db.tx_context(purpose="SYSTEM_CLEANUP") as (conn, _):
        assert conn.execute(text("SELECT count(*) FROM fs_private.scopes WHERE owner_id = :s"), {"s": str(subj)}).scalar_one() == 0
        assert conn.execute(text("SELECT count(*) FROM fs_private.demo_sessions WHERE owner_id = :s"), {"s": str(subj)}).scalar_one() == 0
        assert conn.execute(text("SELECT count(*) FROM fs_private.role_grants WHERE subject = :s"), {"s": str(subj)}).scalar_one() == 0
        req = (
            conn.execute(
                text(
                    """
                    SELECT status, created_scope_id FROM fs_private.idempotency_requests
                     WHERE operation = 'API-005' AND bootstrap_subject = :s AND key = 'fault-boot-key'
                    """
                ),
                {"s": str(subj)},
            )
            .mappings()
            .one()
        )
        assert req["status"] == "FAILED_TERMINAL"
        assert req["created_scope_id"] is None

        # Conservative quota reservation settled as 1 consumed attempt (no leaked RESERVED counter).
        qrow = (
            conn.execute(
                text("SELECT used, reserved FROM fs_private.quota_counters WHERE resource = 'demo_admissions' AND scope_key = 'global'")
            )
            .mappings()
            .one()
        )
        assert Decimal(str(qrow["used"])) == Decimal("1")
        assert Decimal(str(qrow["reserved"])) == Decimal("0")

        # Cleanup removes orphan user when DB has zero active session, and is idempotent.
        assert orphans.cleanup_orphan_auth_user(conn, subj) is True
        assert orphans.cleanup_orphan_auth_user(conn, subj) is False
    assert orphans.orphan_count() == 0


def test_tc10_orphan_backlog_halting_and_high_watermark_denial(p2_env: dict[str, Any]) -> None:
    """TC-10: Bootstrap admission halts when orphan backlog >= cap OR quota utilization >= 80%."""
    bootstrap: BootstrapAndAuthService = p2_env["bootstrap"]
    orphans: OrphanAuthAdapter = p2_env["orphans"]
    db: DatabaseManager = p2_env["db"]

    orphan_subjects = [uuid4() for _ in range(5)]
    for idx, osbj in enumerate(orphan_subjects):
        with pytest.raises(ApiError):
            bootstrap.bootstrap_demo_session(
                authorization=_auth_headers(osbj)["Authorization"],
                idempotency_key=f"bklg-{idx}",
                scenario_id="F-R01",
                inject_fault_before_commit=True,
            )
    assert orphans.orphan_count() == 5

    # Next fresh user MUST fail closed with ADMISSION_FROZEN_BACKLOG before touching DB counters.
    blocked_subj = uuid4()
    with pytest.raises(ApiError) as frozen_exc:
        bootstrap.bootstrap_demo_session(
            authorization=_auth_headers(blocked_subj)["Authorization"],
            idempotency_key="blocked-by-backlog",
            scenario_id="F-R01",
        )
    assert frozen_exc.value.status_code == 503
    assert frozen_exc.value.code == "ADMISSION_FROZEN_BACKLOG"

    # Cleanup all 5 orphans -> backlog drops to 0 -> bootstrap recovers.
    with db.tx_context(purpose="SYSTEM_CLEANUP") as (conn, _):
        for osbj in orphan_subjects:
            orphans.cleanup_orphan_auth_user(conn, osbj)
        assert orphans.orphan_count() == 0

    code, body = bootstrap.bootstrap_demo_session(
        authorization=_auth_headers(blocked_subj)["Authorization"],
        idempotency_key="recovered-after-cleanup",
        scenario_id="F-R01",
    )
    assert code == 201
    assert "scope_id" in body


def test_tc11_postgrest_private_denial_and_cache_control(p2_env: dict[str, Any]) -> None:
    """TC-11: Live PostgREST on :5434 exposes health_info only, denies all fs_private tables, & API sets no-store."""
    # Verify live PostgREST allows only public health_info view and rejects operational tables/schema paths.
    with httpx.Client(base_url=POSTGREST_BASE_URL, timeout=5.0) as http:
        ok_resp = http.get("/health_info")
        assert ok_resp.status_code == 200
        assert ok_resp.json() == [{"status": "ok", "operational_tables_private": True}]

        for forbidden_path in (
            "/replay_runs",
            "/transactions",
            "/decisions",
            "/source_truth",
            "/approvals",
            "/quota_counters",
            "/idempotency_requests",
            "/events_outbox",
            "/audit_logs",
            "/fs_private.transactions",
        ):
            r = http.get(forbidden_path)
            assert r.status_code in {401, 403, 404}, f"PostgREST exposed {forbidden_path}: {r.status_code}"

    # Verify DB browser roles cannot directly read any private operational or ground truth table.
    db_root = DatabaseManager(dsn=POSTGRES_MIGRATOR_DSN, pool_size=2, max_overflow=0)
    try:
        with db_root.engine.connect() as conn:
            for browser_role in ("fs_browser_anon", "fs_browser_auth"):
                conn.execute(text(f"SET LOCAL ROLE {browser_role}"))
                for tbl in ("transactions", "decisions", "source_truth", "approvals", "audit_logs", "quota_counters"):
                    with pytest.raises(DBAPIError):
                        conn.execute(text(f"SELECT count(*) FROM fs_private.{tbl}"))
                    conn.rollback()
                    conn.execute(text(f"SET LOCAL ROLE {browser_role}"))
                conn.rollback()
    finally:
        db_root.engine.dispose()

    # Verify FastAPI operational + health responses carry strict Cache-Control & zero credentials.
    client: TestClient = p2_env["client"]
    h = client.get("/api/v1/system/health")
    assert h.status_code == 200
    assert h.headers["cache-control"] == "private, no-store"
    assert h.headers["x-content-type-options"] == "nosniff"
    body_text = json.dumps(h.json())
    assert "fs_local_" not in body_text
    assert "postgresql://" not in body_text


def test_tc12_pool_reuse_rls_context_and_idor(p2_env: dict[str, Any]) -> None:
    """TC-12: Pooled connections reset SET LOCAL across COMMIT & ROLLBACK; cross-scope IDOR returns non-existence."""
    client: TestClient = p2_env["client"]
    replay: ReplayAndGovernanceService = p2_env["replay"]
    bootstrap: BootstrapAndAuthService = p2_env["bootstrap"]

    subj_a, scope_a, run_a = _create_session_and_start_run(client)
    ctx_a = bootstrap.resolve_authorized_context(
        authorization=_auth_headers(subj_a)["Authorization"],
        required_permission="replay.score",
        requested_scope_id=scope_a,
    )
    batch_a = replay.run_batch(ctx_a, run_id=run_a, expected_cursor=10, batch_size=2, idempotency_key="tx-a-1")
    tx_a_id = batch_a["items"][0]["transaction_id"]

    # Create isolated Scope B.
    subj_b, scope_b, run_b = _create_session_and_start_run(client)

    # Cross-scope reads and header mismatches MUST return 404 NOT_FOUND_OR_SCOPE cleanly.
    r_cross_run = client.get(f"/api/v1/replay/{run_a}/status", headers=_auth_headers(subj_b, scope_id=scope_b))
    assert r_cross_run.status_code == 404
    assert r_cross_run.json()["code"] == "NOT_FOUND_OR_SCOPE"

    r_cross_tx = client.get(f"/api/v1/transactions/{tx_a_id}", headers=_auth_headers(subj_b, scope_id=scope_b))
    assert r_cross_tx.status_code == 404
    assert r_cross_tx.json()["code"] == "NOT_FOUND_OR_SCOPE"

    r_forged_scope_hdr = client.get(f"/api/v1/replay/{run_a}/status", headers=_auth_headers(subj_b, scope_id=scope_a))
    assert r_forged_scope_hdr.status_code == 404
    assert r_forged_scope_hdr.json()["code"] == "NOT_FOUND_OR_SCOPE"

    # RBAC separation & StrictInt validation (finding-02, finding-07):
    # Role V holds transactions.read (200 list) but lacks transactions.detail (403 detail) & demo.control (403 terminate).
    viewer_subj = uuid4()
    _promote_scope_and_grant_human(p2_env["db"], scope_id=scope_a, actor_id=viewer_subj, role_id=ROLE_V_UUID, granted_by=subj_a)
    assert client.get("/api/v1/transactions", headers=_auth_headers(viewer_subj, scope_id=scope_a)).status_code == 200
    assert client.get(f"/api/v1/transactions/{tx_a_id}", headers=_auth_headers(viewer_subj, scope_id=scope_a)).status_code == 403
    assert client.post(f"/api/v1/demo/sessions/{scope_a}/terminate", headers=_auth_headers(viewer_subj, scope_id=scope_a)).status_code == 403
    # JSON boolean coerced to int must be rejected 422 VALIDATION_ERROR (ANTI-FS-004).
    r_bool = client.post(
        "/api/v1/replay/batch",
        json={"run_id": str(run_a), "expected_cursor": True, "batch_size": 1},
        headers=_auth_headers(subj_a, scope_id=scope_a, idempotency_key="bool-trap"),
    )
    assert r_bool.status_code == 422

    # Raw pool_size=1 verification: verify SET LOCAL resets on COMMIT & ROLLBACK and RLS never leaks Scope A -> Scope B!
    tiny_db = DatabaseManager(dsn=POSTGRES_API_DSN, pool_size=1, max_overflow=0)
    try:
        with tiny_db.tx_context(purpose="SCOPED_API", scope_id=scope_a, subject=subj_a) as (conn, _):
            cnt_a = conn.execute(text("SELECT count(*) FROM fs_private.transactions")).scalar_one()
            assert cnt_a == 2

        # Pooled connection checked out again WITHOUT scope context sees 0 rows via NOBYPASSRLS RLS!
        with pytest.raises(RuntimeError):
            with tiny_db.tx_context(purpose="SCOPED_API", scope_id=scope_a, subject=subj_a) as (conn, _):
                assert conn.execute(text("SELECT fs_private.ctx_scope_id()")).scalar_one() == scope_a
                raise RuntimeError("trigger rollback")

        with tiny_db.tx_context(purpose="SCOPED_API", scope_id=scope_b, subject=subj_b) as (conn, _):
            assert conn.execute(text("SELECT fs_private.ctx_scope_id()")).scalar_one() == scope_b
            assert conn.execute(text("SELECT count(*) FROM fs_private.transactions")).scalar_one() == 0

        with tiny_db.engine.connect() as raw_conn:
            assert raw_conn.execute(text("SELECT nullif(current_setting('app.current_scope_id', true), '')")).scalar_one() is None
            assert raw_conn.execute(text("SELECT count(*) FROM fs_private.transactions")).scalar_one() == 0
            raw_conn.commit()
    finally:
        tiny_db.engine.dispose()


def test_tc13_system_actor_isolation_and_maker_checker_matrix(p2_env: dict[str, Any]) -> None:
    """TC-13 (IS-07, IS-08, FSC-03): SYSTEM actors cannot own scopes/grants/bundles; HUMAN checkers verified."""
    db: DatabaseManager = p2_env["db"]
    client: TestClient = p2_env["client"]
    bootstrap: BootstrapAndAuthService = p2_env["bootstrap"]
    replay: ReplayAndGovernanceService = p2_env["replay"]

    # 1. SYSTEM actor cannot own a scope or hold role_grants (blocked at PostgreSQL trigger level).
    with db.tx_context(purpose="SYSTEM_CLEANUP") as (conn, _):
        with pytest.raises(DBAPIError):
            conn.execute(
                text("INSERT INTO fs_private.scopes (id, kind, owner_id, state) VALUES (:id, 'LOCAL', :owner, 'ACTIVE')"),
                {"id": str(uuid4()), "owner": str(BOOTSTRAP_ACTOR_UUID)},
            )
    with db.tx_context(purpose="SYSTEM_CLEANUP") as (conn, _):
        with pytest.raises(DBAPIError):
            conn.execute(
                text("INSERT INTO fs_private.role_grants (id, subject, role_id, scope_id, granted_by) VALUES (:id, :subj, :rid, :sid, :by_id)"),
                {
                    "id": str(uuid4()),
                    "subj": str(BOOTSTRAP_ACTOR_UUID),
                    "rid": str(ROLE_A_UUID),
                    "sid": str(uuid4()),
                    "by_id": str(BOOTSTRAP_ACTOR_UUID),
                },
            )

    # 2. Setup scope + two distinct HUMAN principals: maker_human (role F) & checker_human (role R) & admin (role A).
    maker_subj, scope_id, run_id = _create_session_and_start_run(client)
    checker_subj = uuid4()
    admin_subj = uuid4()
    _promote_scope_and_grant_human(db, scope_id=scope_id, actor_id=maker_subj, role_id=ROLE_F_UUID, granted_by=maker_subj)
    _promote_scope_and_grant_human(db, scope_id=scope_id, actor_id=checker_subj, role_id=ROLE_R_UUID, granted_by=maker_subj)
    _promote_scope_and_grant_human(db, scope_id=scope_id, actor_id=admin_subj, role_id=ROLE_A_UUID, granted_by=maker_subj)

    ctx_maker = bootstrap.resolve_authorized_context(
        authorization=_auth_headers(maker_subj)["Authorization"],
        required_permission="policies.create",
        requested_scope_id=scope_id,
    )

    # Submit POLICY version as maker_subj; self-approve & hash tamper fail; checker_subj approves cleanly.
    pv = replay.submit_policy_version(ctx_maker, name="cost-matrix-v2", config={"review_threshold": 0.65})
    pv_id = pv["policy_version_id"]
    pv_hash = pv["target_hash"]

    r_self_pol = client.post(
        f"/api/v1/policies/{pv_id}/approve",
        json={"target_revision": 1, "target_hash": pv_hash, "result": "APPROVED", "reason": "Self try"},
        headers=_auth_headers(maker_subj, scope_id=scope_id),
    )
    assert r_self_pol.status_code in {403}

    r_tamper_pol = client.post(
        f"/api/v1/policies/{pv_id}/approve",
        json={"target_revision": 1, "target_hash": "0" * 64, "result": "APPROVED", "reason": "Tampered hash"},
        headers=_auth_headers(checker_subj, scope_id=scope_id),
    )
    assert r_tamper_pol.status_code == 409

    r_ok_pol = client.post(
        f"/api/v1/policies/{pv_id}/approve",
        json={"target_revision": 1, "target_hash": pv_hash, "result": "APPROVED", "reason": "Valid reviewer approval"},
        headers=_auth_headers(checker_subj, scope_id=scope_id),
    )
    assert r_ok_pol.status_code == 200, r_ok_pol.text
    assert r_ok_pol.json()["status"] == "APPROVED"

    # Stage BUNDLE as maker_subj (FSC-03): SANDBOX_CHECKER denied at API AND SQL trigger; tamper denied; distinct HUMAN checker succeeds!
    staged = replay.stage_release_bundle(ctx_maker, policy_version_id=UUID(pv_id))
    bundle_id = staged["bundle_id"]
    bundle_hash = staged["content_hash"]

    # Simulated flag for BUNDLE MUST fail 403!
    r_sim_bundle = client.post(
        f"/api/v1/local/models/{bundle_id}/approve",
        json={"target_revision": 1, "target_hash": bundle_hash, "result": "APPROVED", "reason": "Simulated disallowed", "simulated": True},
        headers=_auth_headers(checker_subj, scope_id=scope_id),
    )
    assert r_sim_bundle.status_code == 403

    # Direct SQL attempt using SANDBOX_CHECKER for BUNDLE MUST be blocked by DB trigger trg_approvals_actor_guard!
    assert ctx_maker.sandbox_checker_id is not None
    with db.tx_context(purpose="SCOPED_API", scope_id=scope_id, subject=checker_subj) as (conn, _):
        with pytest.raises(DBAPIError):
            conn.execute(
                text(
                    """
                    INSERT INTO fs_private.approvals (
                        id, scope_id, target_type, bundle_id, target_hash, target_revision,
                        simulated, maker, checker, result, reason
                    ) VALUES (
                        :aid, :sid, 'BUNDLE', :bid, :thash, 1, true, :maker, :checker, 'APPROVED', 'SQL bypass try'
                    )
                    """
                ),
                {
                    "aid": str(uuid4()),
                    "sid": str(scope_id),
                    "bid": bundle_id,
                    "thash": bundle_hash,
                    "maker": str(maker_subj),
                    "checker": str(ctx_maker.sandbox_checker_id),
                },
            )

    # Stale pointer revision or hash mismatch rejects cleanly without incrementing pointer.
    r_bad_rev = client.post(
        f"/api/v1/local/models/{bundle_id}/approve",
        json={
            "target_revision": 1,
            "target_hash": bundle_hash,
            "result": "APPROVED",
            "reason": "Stale pointer test",
            "expected_pointer_revision": 99,
        },
        headers=_auth_headers(checker_subj, scope_id=scope_id),
    )
    assert r_bad_rev.status_code == 409

    # Valid distinct HUMAN checker activates bundle & increments active_pointers.version (1 -> 2).
    r_ok_bundle = client.post(
        f"/api/v1/local/models/{bundle_id}/approve",
        json={
            "target_revision": 1,
            "target_hash": bundle_hash,
            "result": "APPROVED",
            "reason": "Independent HUMAN reviewer approves verified bundle",
            "expected_pointer_revision": 1,
        },
        headers=_auth_headers(checker_subj, scope_id=scope_id),
    )
    assert r_ok_bundle.status_code == 200, r_ok_bundle.text
    assert r_ok_bundle.json()["status"] == "ACTIVE"
    assert r_ok_bundle.json()["pointer_revision"] == 2

    # Case IS-07 maker-checker via API-036 + API-042 on a REVIEW event decision.
    ctx_exec = bootstrap.resolve_authorized_context(
        authorization=_auth_headers(maker_subj)["Authorization"],
        required_permission="replay.score",
        requested_scope_id=scope_id,
    )
    replay.register_custom_event(
        run_id,
        SourceEventSpec(
            source_order=11,
            source_tx_id="tx-case-11",
            customer_key="cust-case",
            amount=250.00,
            unit="IDR",
            event_time=datetime(2026, 1, 2, 12, 1, 0, tzinfo=timezone.utc),
            prior_history=(),
        ),
    )
    b = replay.run_batch(ctx_exec, run_id=run_id, expected_cursor=10, batch_size=1, idempotency_key="case-batch-1")
    decision_id = b["items"][0]["decision_id"]

    # Ensure alert exists even if decision picked APPROVE/REVIEW by seeding REVIEW event directly via amount=8500 or explicit alert:
    # Let's trigger an actual high-prior REVIEW event on cursor 11 -> 12 for case test.
    replay.register_custom_event(
        run_id,
        SourceEventSpec(
            source_order=12,
            source_tx_id="tx-case-12",
            customer_key="cust-case-review",
            amount=900.00,
            unit="IDR",
            event_time=datetime(2026, 1, 2, 12, 5, 0, tzinfo=timezone.utc),
            prior_history=(
                (datetime(2026, 1, 2, 11, 10, 0, tzinfo=timezone.utc), 1, 900.0),
                (datetime(2026, 1, 2, 11, 20, 0, tzinfo=timezone.utc), 2, 950.0),
                (datetime(2026, 1, 2, 11, 30, 0, tzinfo=timezone.utc), 3, 980.0),
            ),
        ),
    )
    b2 = replay.run_batch(ctx_exec, run_id=run_id, expected_cursor=11, batch_size=1, idempotency_key="case-batch-2")
    rev_dec_id = b2["items"][0]["decision_id"]

    c_resp = client.post(
        "/api/v1/cases",
        json={"decision_id": rev_dec_id, "proposed_disposition": "FRAUD", "reason": "Confirmed velocity escalation"},
        headers=_auth_headers(maker_subj, scope_id=scope_id),
    )
    assert c_resp.status_code == 200, c_resp.text
    case_id = c_resp.json()["case_id"]
    case_hash = c_resp.json()["target_hash"]

    # Same maker attempting API-042 approval is rejected 403!
    c_self = client.post(
        f"/api/v1/cases/{case_id}/decision",
        json={"target_revision": 1, "target_hash": case_hash, "result": "APPROVED", "reason": "Self approve try"},
        headers=_auth_headers(maker_subj, scope_id=scope_id),
    )
    assert c_self.status_code == 403

    # Distinct HUMAN checker (role R) approves case -> closes case & decrements active review slot!
    # Also test genuine Role R maker self-approve block, Admin denial, simulated=true denial, & post-CLOSED state guard.
    assert (
        client.post(
            f"/api/v1/cases/{case_id}/decision",
            json={"target_revision": 1, "target_hash": case_hash, "result": "APPROVED", "reason": "Admin forbidden"},
            headers=_auth_headers(admin_subj, scope_id=scope_id),
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/cases/{case_id}/decision",
            json={"target_revision": 1, "target_hash": case_hash, "result": "APPROVED", "reason": "Simulated disallowed", "simulated": True},
            headers=_auth_headers(checker_subj, scope_id=scope_id),
        ).status_code
        == 403
    )
    c_ok = client.post(
        f"/api/v1/cases/{case_id}/decision",
        json={"target_revision": 1, "target_hash": case_hash, "result": "APPROVED", "reason": "Independent approval"},
        headers=_auth_headers(checker_subj, scope_id=scope_id),
    )
    assert c_ok.status_code == 200, c_ok.text
    assert c_ok.json()["case_state"] == "CLOSED"
    assert c_ok.json()["slot_released"] is True

    # Re-approving/rejecting already CLOSED case must fail cleanly 409 INVALID_STATE!
    c_closed_reject = client.post(
        f"/api/v1/cases/{case_id}/decision",
        json={"target_revision": 1, "target_hash": case_hash, "result": "REJECTED", "reason": "Late revert try"},
        headers=_auth_headers(checker_subj, scope_id=scope_id),
    )
    assert c_closed_reject.status_code == 409
    assert c_closed_reject.json()["code"] == "INVALID_STATE"

    # Genuine same-identity maker==checker rejection even when principal holds ROLE R!
    checker_pv = replay.submit_policy_version(
        bootstrap.resolve_authorized_context(
            authorization=_auth_headers(checker_subj)["Authorization"],
            required_permission="policies.create",
            requested_scope_id=scope_id,
        ),
        name="checker-self-pol",
        config={"threshold": 0.9},
    )
    r_genuine_self = client.post(
        f"/api/v1/policies/{checker_pv['policy_version_id']}/approve",
        json={"target_revision": 1, "target_hash": checker_pv["target_hash"], "result": "APPROVED", "reason": "Role R self approve"},
        headers=_auth_headers(checker_subj, scope_id=scope_id),
    )
    assert r_genuine_self.status_code == 403


def test_tc14_expiry_realtime_revocation_and_polling_fallback(p2_env: dict[str, Any]) -> None:
    """TC-14 (IS-10): Realtime subscription & buffered events revoked immediately on terminate; poll >= 5s enforced."""
    client: TestClient = p2_env["client"]
    notifications: ScopedNotificationBroker = p2_env["notifications"]
    replay: ReplayAndGovernanceService = p2_env["replay"]
    bootstrap: BootstrapAndAuthService = p2_env["bootstrap"]

    subj, scope_id, run_id = _create_session_and_start_run(client)
    t0 = datetime(2026, 2, 1, 10, 0, 0, tzinfo=timezone.utc)
    ctx0 = bootstrap.resolve_authorized_context(
        authorization=_auth_headers(subj)["Authorization"],
        required_permission="replay.read",
        requested_scope_id=scope_id,
    )
    with p2_env["db"].tx_context(purpose="SCOPED_API", scope_id=scope_id, subject=subj) as (conn, _):
        sub_id = notifications.subscribe(
            conn, subscription_id=str(uuid4()), scope_id=scope_id, session_id=ctx0.session_id, subject=subj, now=t0
        )

    with p2_env["db"].tx_context(purpose="SCOPED_API", scope_id=scope_id, subject=subj) as (conn, _):
        sent = notifications.publish_if_eligible(
            conn,
            envelope=NotificationEnvelope(
                scope_id=scope_id,
                resource_type="REPLAY_RUN",
                resource_id=run_id,
                version=1,
                event_kind="STARTED",
                emitted_at=t0,
            ),
            now=t0,
        )
        assert sent == 1

    active, msgs = notifications.poll_subscription(sub_id)
    assert active is True
    assert len(msgs) == 1
    assert msgs[0].event_kind == "STARTED"

    # Polling fallback enforces >= 5s interval strictly!
    ctx = bootstrap.resolve_authorized_context(
        authorization=_auth_headers(subj)["Authorization"],
        required_permission="replay.read",
        requested_scope_id=scope_id,
    )
    replay.list_events_cursor(ctx, run_id=run_id, since_cursor=0, as_polling=True, now=t0)
    with pytest.raises(ApiError) as poll_fast:
        replay.list_events_cursor(ctx, run_id=run_id, since_cursor=0, as_polling=True, now=t0 + timedelta(seconds=2))
    assert poll_fast.value.status_code == 429
    assert poll_fast.value.retry_after == 5

    replay.list_events_cursor(ctx, run_id=run_id, since_cursor=0, as_polling=True, now=t0 + timedelta(seconds=5))

    # Immediate API-009 terminate revokes realtime channel and denies subsequent publish/poll!
    term = client.post(
        f"/api/v1/demo/sessions/{scope_id}/terminate",
        headers=_auth_headers(subj, scope_id=scope_id),
    )
    assert term.status_code == 200
    active_after, msgs_after = notifications.poll_subscription(sub_id)
    assert active_after is False
    assert msgs_after == []
    with p2_env["db"].tx_context(purpose="SYSTEM_CLEANUP", scope_id=scope_id) as (conn, _):
        published_after = notifications.publish_if_eligible(
            conn,
            envelope=NotificationEnvelope(
                scope_id=scope_id,
                resource_type="REPLAY_RUN",
                resource_id=run_id,
                version=2,
                event_kind="AFTER_TERMINATE",
                emitted_at=t0 + timedelta(seconds=7),
            ),
            now=t0 + timedelta(seconds=7),
        )
        assert published_after == 0


def test_tc15_deterministic_replay_end_to_end(p2_env: dict[str, Any]) -> None:
    """TC-15 (F-R01): Full atomic replay batch -> transactions, snapshots, decisions, outbox -> inbox idempotency."""
    client: TestClient = p2_env["client"]
    replay: ReplayAndGovernanceService = p2_env["replay"]
    bootstrap: BootstrapAndAuthService = p2_env["bootstrap"]

    subj, scope_id, run_id = _create_session_and_start_run(client, initial_cursor=10)
    r_batch = client.post(
        "/api/v1/replay/batch",
        json={"run_id": str(run_id), "expected_cursor": 10, "batch_size": 5, "scenario_id": "F-R01"},
        headers=_auth_headers(subj, scope_id=scope_id, idempotency_key="f-r01-b1"),
    )
    assert r_batch.status_code == 200, r_batch.text
    data = r_batch.json()
    assert data["batch_status"] == "COMPLETED"
    assert data["committed_cursor"] == 15
    assert len(data["items"]) == 5
    for item in data["items"]:
        assert item["decision_status"] == STATUS_SCORED
        assert item["action"] in {"APPROVE", "VERIFY", "REVIEW", "DECLINE"}

    # Verify API-012 status, API-011 cursor events, API-013 list, API-014 transaction detail.
    st = client.get(f"/api/v1/replay/{run_id}/status", headers=_auth_headers(subj, scope_id=scope_id))
    assert st.status_code == 200
    assert st.json()["cursor"] == 15

    evs = client.get(f"/api/v1/replay/{run_id}/events?since_cursor=10", headers=_auth_headers(subj, scope_id=scope_id))
    assert evs.status_code == 200
    assert len(evs.json()["items"]) == 5

    txs = client.get(f"/api/v1/transactions?run_id={run_id}&after_order=10", headers=_auth_headers(subj, scope_id=scope_id))
    assert txs.status_code == 200
    assert len(txs.json()["items"]) == 5

    bad_sort = client.get("/api/v1/transactions?sort_by=random_col", headers=_auth_headers(subj, scope_id=scope_id))
    assert bad_sort.status_code == 422

    first_tx_id = data["items"][0]["transaction_id"]
    detail = client.get(f"/api/v1/transactions/{first_tx_id}", headers=_auth_headers(subj, scope_id=scope_id))
    assert detail.status_code == 200
    assert detail.json()["feature_snapshot"] is not None
    assert detail.json()["decision"]["status"] == STATUS_SCORED

    # Drain outbox -> inbox once; duplicate replay absorbed safely.
    ctx = bootstrap.resolve_authorized_context(
        authorization=_auth_headers(subj)["Authorization"],
        required_permission="replay.score",
        requested_scope_id=scope_id,
    )
    drain1 = replay.drain_outbox_to_inbox(ctx)
    assert drain1["delivered"] == 5
    drain2 = replay.drain_outbox_to_inbox(ctx, simulate_duplicate_delivery=True)
    assert drain2["delivered"] == 0
    assert drain2["duplicates_absorbed"] == 5


def test_tc16_20_way_parallel_cursor_race_and_100_retries(p2_env: dict[str, Any]) -> None:
    """TC-16 (F-R02): 20 parallel contenders at same cursor -> exact 1 winner; 100 identical retries -> 0 duplicates."""
    client: TestClient = p2_env["client"]
    db: DatabaseManager = p2_env["db"]
    replay: ReplayAndGovernanceService = p2_env["replay"]
    bootstrap: BootstrapAndAuthService = p2_env["bootstrap"]

    subj, scope_id, run_id = _create_session_and_start_run(client, initial_cursor=10)
    ctx = bootstrap.resolve_authorized_context(
        authorization=_auth_headers(subj)["Authorization"],
        required_permission="replay.score",
        requested_scope_id=scope_id,
    )

    barrier = threading.Barrier(20)
    outcomes: list[tuple[str, int | dict[str, Any]]] = []

    def _contender(idx: int) -> None:
        barrier.wait()
        try:
            res = replay.run_batch(
                ctx,
                run_id=run_id,
                expected_cursor=10,
                batch_size=3,
                idempotency_key=f"race-20-{idx}",
                scenario_id="F-R02",
            )
            outcomes.append(("WIN", res))
        except ApiError as exc:
            outcomes.append((exc.code, exc.status_code))

    with ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(_contender, i) for i in range(20)]
        for f in futs:
            f.result()

    winners = [res for kind, res in outcomes if kind == "WIN"]
    conflicts = [st for kind, st in outcomes if kind != "WIN"]
    assert len(winners) == 1, f"Expected exact 1 winner among 20 contenders, got {outcomes}"
    assert len(conflicts) == 19
    assert all(st == 409 for st in conflicts)

    winner_resp = winners[0]
    assert isinstance(winner_resp, dict)
    assert winner_resp["committed_cursor"] == 13

    # Query exact winning key directly from DB so we replay all 100 retries on the winning key!
    with db.tx_context(purpose="SCOPED_API", scope_id=scope_id, subject=subj) as (conn, _):
        win_key = conn.execute(
            text(
                """
                SELECT key FROM fs_private.idempotency_requests
                 WHERE scope_id = :sid AND operation = 'API-010' AND status = 'COMPLETED'
                 LIMIT 1
                """
            ),
            {"sid": str(scope_id)},
        ).scalar_one()

    for _ in range(100):
        replay_res = replay.run_batch(
            ctx,
            run_id=run_id,
            expected_cursor=10,
            batch_size=3,
            idempotency_key=str(win_key),
            scenario_id="F-R02",
        )
        assert replay_res == winner_resp

    with db.tx_context(purpose="SCOPED_API", scope_id=scope_id, subject=subj) as (conn, _):
        tx_count = conn.execute(
            text("SELECT count(*) FROM fs_private.transactions WHERE scope_id = :sid AND replay_id = :rid"),
            {"sid": str(scope_id), "rid": str(run_id)},
        ).scalar_one()
        attempt_metrics = conn.execute(
            text("SELECT count(*) FROM fs_private.usage_metrics WHERE scope_id = :sid AND resource = 'replay_attempts'"),
            {"sid": str(scope_id)},
        ).scalar_one()
        assert int(tx_count) == 3
        assert int(attempt_metrics) >= 119  # 19 denied 409 attempts + 100 idempotent replays


def test_tc17_crash_after_partial_commit_and_lease_fencing(p2_env: dict[str, Any]) -> None:
    """TC-17 (F-R03): Crash mid-batch leaves durable prefix, rejects active-lease overlap, recovers at epoch+1, fences stale worker."""
    client: TestClient = p2_env["client"]
    db: DatabaseManager = p2_env["db"]
    replay: ReplayAndGovernanceService = p2_env["replay"]
    bootstrap: BootstrapAndAuthService = p2_env["bootstrap"]

    subj, scope_id, run_id = _create_session_and_start_run(client, initial_cursor=10)
    ctx = bootstrap.resolve_authorized_context(
        authorization=_auth_headers(subj)["Authorization"],
        required_permission="replay.score",
        requested_scope_id=scope_id,
    )
    t0 = datetime(2026, 2, 1, 12, 0, 0, tzinfo=timezone.utc)

    # Worker 1 crashes AFTER durably committing 11 and 12 of [11..15].
    with pytest.raises(ApiError) as crash_exc:
        replay.run_batch(
            ctx,
            run_id=run_id,
            expected_cursor=10,
            batch_size=5,
            idempotency_key="f-r03-key",
            scenario_id="F-R03",
            lease_seconds=20,
            now_provider=lambda: t0,
            faults=FaultInjector(crash_after_order=12),
        )
    assert crash_exc.value.status_code == 503
    assert crash_exc.value.code == "WORKER_CRASHED"

    # Before lease expiry (+5s): duplicate key receives 409 REQUEST_IN_PROGRESS.
    with pytest.raises(ApiError) as active_exc:
        replay.run_batch(
            ctx,
            run_id=run_id,
            expected_cursor=10,
            batch_size=5,
            idempotency_key="f-r03-key",
            scenario_id="F-R03",
            lease_seconds=20,
            now_provider=lambda: t0 + timedelta(seconds=5),
        )
    assert active_exc.value.status_code == 409
    assert active_exc.value.code == "REQUEST_IN_PROGRESS"

    # Simulate stale worker (epoch 1) waking up AFTER epoch 2 hijacks lease upon expiry (+25s):
    stolen = {"done": False}

    def _preempt_with_epoch2(_ep1: int, _tok1: UUID) -> None:
        if not stolen["done"]:
            stolen["done"] = True
            # Newer epoch steals & finishes batch cleanly while old worker was paused before scoring!
            replay.run_batch(
                ctx,
                run_id=run_id,
                expected_cursor=10,
                batch_size=5,
                idempotency_key="f-r03-key",
                scenario_id="F-R03",
                lease_seconds=20,
                now_provider=lambda: t0 + timedelta(seconds=50),
            )

    # First let's run an explicit pre-empted attempt by forcing a crash AFTER lease expiry or testing stale fence directly:
    # Actually _preempt_with_epoch2 runs on another key or same? If same key hits COMPLETED on retry, Phase B fencing triggers!
    # Wait: _preempt_with_epoch2 runs during recovery when t >= t0+25 -> worker A starts at epoch 2, _preempt runs -> completes at epoch 3 -> worker A enters Phase B with epoch 2 -> FENCED (409 FENCE_EPOCH_STALE)!
    with pytest.raises(ApiError) as fenced_exc:
        replay.run_batch(
            ctx,
            run_id=run_id,
            expected_cursor=10,
            batch_size=5,
            idempotency_key="f-r03-key",
            scenario_id="F-R03",
            lease_seconds=20,
            now_provider=lambda: t0 + timedelta(seconds=25),
            faults=FaultInjector(on_before_scoring=_preempt_with_epoch2),
        )
    assert fenced_exc.value.status_code == 409
    assert fenced_exc.value.code == "LEASE_EXPIRED"

    # Authoritative state has exact 5 committed transactions (11..15) with ZERO duplicates from partial crash or fence!
    with db.tx_context(purpose="SCOPED_API", scope_id=scope_id, subject=subj) as (conn, _):
        orders = conn.execute(
            text("SELECT source_order FROM fs_private.transactions WHERE scope_id = :sid AND replay_id = :rid ORDER BY source_order"),
            {"sid": str(scope_id), "rid": str(run_id)},
        ).scalars().all()
        assert list(orders) == [11, 12, 13, 14, 15]
        cur = conn.execute(
            text("SELECT cursor FROM fs_private.replay_runs WHERE scope_id = :sid AND id = :rid"),
            {"sid": str(scope_id), "rid": str(run_id)},
        ).scalar_one()
        assert int(cur) == 15


def test_tc18_dropped_response_and_retryable_partial_terminal(p2_env: dict[str, Any]) -> None:
    """TC-18 (F-R04): Dropped network response replays durable commit; mid-batch retryable error preserves prefix gaplessness."""
    client: TestClient = p2_env["client"]
    replay: ReplayAndGovernanceService = p2_env["replay"]
    bootstrap: BootstrapAndAuthService = p2_env["bootstrap"]

    subj, scope_id, run_id = _create_session_and_start_run(client, initial_cursor=10)
    ctx = bootstrap.resolve_authorized_context(
        authorization=_auth_headers(subj)["Authorization"],
        required_permission="replay.score",
        requested_scope_id=scope_id,
    )

    # Case 1: Response dropped AFTER durable terminal commit -> client gets 503, retries SAME key -> exact committed result!
    with pytest.raises(ApiError) as drop_exc:
        replay.run_batch(
            ctx,
            run_id=run_id,
            expected_cursor=10,
            batch_size=3,
            idempotency_key="f-r04-drop",
            scenario_id="F-R04",
            faults=FaultInjector(drop_response_after_commit=True),
        )
    assert drop_exc.value.status_code == 503
    assert drop_exc.value.code == "RESPONSE_DELIVERY_LOST"

    retried = replay.run_batch(
        ctx,
        run_id=run_id,
        expected_cursor=10,
        batch_size=3,
        idempotency_key="f-r04-drop",
        scenario_id="F-R04",
    )
    assert retried["batch_status"] == "COMPLETED"
    assert retried["committed_cursor"] == 13

    # Case 2: Retryable fault at order 15 in [14, 15, 16] -> 14 commits SCORED, 15 stops batch PARTIAL_TERMINAL without 16 overtaking!
    partial = replay.run_batch(
        ctx,
        run_id=run_id,
        expected_cursor=13,
        batch_size=3,
        idempotency_key="f-r04-partial",
        scenario_id="F-R04",
        faults=FaultInjector(retryable_fault_orders=frozenset({15})),
    )
    assert partial["batch_status"] == "PARTIAL_TERMINAL"
    assert partial["retry_directive"] == "NEW_SUFFIX_KEY"
    assert partial["committed_cursor"] == 14
    assert partial["items"][0]["decision_status"] == STATUS_SCORED
    assert partial["items"][1]["status"] == "RETRYABLE"
    assert partial["items"][2]["status"] == "NOT_ATTEMPTED"


def test_tc19_quarantine_unscored_and_dlq_resolve(p2_env: dict[str, Any]) -> None:
    """TC-19 (F-R05): Non-finite feature quarantine emits UNSCORED decision, writes DLQ, pauses PAUSED_UNAVAILABLE, and CHECK enforces invariant."""
    client: TestClient = p2_env["client"]
    db: DatabaseManager = p2_env["db"]
    replay: ReplayAndGovernanceService = p2_env["replay"]
    bootstrap: BootstrapAndAuthService = p2_env["bootstrap"]

    subj, scope_id, run_id = _create_session_and_start_run(client, initial_cursor=10)
    ctx = bootstrap.resolve_authorized_context(
        authorization=_auth_headers(subj)["Authorization"],
        required_permission="replay.score",
        requested_scope_id=scope_id,
    )

    # Order 12 carries a NaN extra field -> triggers FeatureQuarantineError!
    replay.register_custom_event(
        run_id,
        SourceEventSpec(
            source_order=12,
            source_tx_id="tx-nan-12",
            customer_key="cust-nan",
            amount=float("nan"),
            unit="IDR",
            event_time=datetime(2026, 1, 2, 12, 2, 0, tzinfo=timezone.utc),
        ),
    )
    res = replay.run_batch(
        ctx,
        run_id=run_id,
        expected_cursor=10,
        batch_size=3,
        idempotency_key="f-r05-quarantine",
        scenario_id="F-R05",
    )
    assert res["batch_status"] == "PARTIAL_TERMINAL"
    assert res["blocked_reason"] == "INVALID_NUMERIC_VALUE"
    assert res["committed_cursor"] == 11
    assert res["items"][0]["decision_status"] == STATUS_SCORED
    assert res["items"][1]["status"] == "QUARANTINED"
    assert res["items"][2]["status"] == "NOT_ATTEMPTED"

    # Verify V06 dead_letters row exists and quarantined order 12 moved run to PAUSED_UNAVAILABLE (recoverable via RESOLVE_QUARANTINE).
    with db.tx_context(purpose="SCOPED_API", scope_id=scope_id, subject=subj) as (conn, _):
        dlq_cnt = conn.execute(
            text("SELECT count(*) FROM fs_private.dead_letters WHERE scope_id = :sid AND replay_id = :rid AND source_order = 12"),
            {"sid": str(scope_id), "rid": str(run_id)},
        ).scalar_one()
        assert int(dlq_cnt) == 1
        q_state = conn.execute(
            text("SELECT state FROM fs_private.replay_runs WHERE scope_id = :sid AND id = :rid"),
            {"sid": str(scope_id), "rid": str(run_id)},
        ).scalar_one()
        assert q_state == "PAUSED_UNAVAILABLE"

    assert (
        client.post(
            "/api/v1/replay/control",
            json={"run_id": str(run_id), "action": "RESUME", "expected_version": 3},
            headers=_auth_headers(subj, scope_id=scope_id, idempotency_key="bypass-quar-resume"),
        ).status_code
        == 409
    )
    r_clear_q = client.post(
        "/api/v1/replay/control",
        json={"run_id": str(run_id), "action": "RESOLVE_QUARANTINE", "expected_version": 3, "reason": "V06 resolved"},
        headers=_auth_headers(subj, scope_id=scope_id, idempotency_key="clear-v06-quar"),
    )
    assert r_clear_q.status_code == 200
    assert r_clear_q.json()["state"] == "RUNNING"

    # Also prove V07 UNSCORED conditional invariant (p=NULL, action='REVIEW') + PAUSED_UNAVAILABLE + RESOLVE_QUARANTINE on a fresh run.
    subj2, scope2, run2 = _create_session_and_start_run(client, initial_cursor=10)
    ctx2 = bootstrap.resolve_authorized_context(
        authorization=_auth_headers(subj2)["Authorization"],
        required_permission="replay.score",
        requested_scope_id=scope2,
    )
    replay.register_custom_event(
        run2,
        SourceEventSpec(
            source_order=11,
            source_tx_id="tx-unscored-11",
            customer_key="cust-unscored",
            amount=100.0,
            unit="IDR",
            event_time=datetime(2026, 1, 2, 12, 1, 0, tzinfo=timezone.utc),
            force_inference_fault=True,
        ),
    )
    u_res = replay.run_batch(
        ctx2,
        run_id=run2,
        expected_cursor=10,
        batch_size=1,
        idempotency_key="f-r05-unscored",
        scenario_id="F-R05",
    )
    assert u_res["items"][0]["decision_status"] == STATUS_UNSCORED

    with db.tx_context(purpose="SCOPED_API", scope_id=scope2, subject=subj2) as (conn, _):
        unscored = (
            conn.execute(
                text(
                    """
                    SELECT d.status, d.action, d.p, d.risk_band
                      FROM fs_private.decisions d
                      JOIN fs_private.transactions t ON t.scope_id = d.scope_id AND t.id = d.transaction_id
                     WHERE d.scope_id = :sid AND t.source_order = 11
                    """
                ),
                {"sid": str(scope2)},
            )
            .mappings()
            .one()
        )
        assert unscored["status"] == STATUS_UNSCORED
        assert unscored["action"] == "REVIEW"
        assert unscored["p"] is None
        assert unscored["risk_band"] is None

        # Verify PostgreSQL CHECK constraint blocks fabricating a fake score on UNSCORED!
        with pytest.raises(DBAPIError):
            conn.execute(
                text("UPDATE fs_private.decisions SET p = 0.50 WHERE scope_id = :sid"),
                {"sid": str(scope2)},
            )

    # Deployment hash mismatch pauses run -> PAUSED_UNAVAILABLE -> RESOLVE_QUARANTINE clears back to RUNNING.
    mm_res = replay.run_batch(
        ctx2,
        run_id=run2,
        expected_cursor=11,
        batch_size=1,
        idempotency_key="f-r05-mismatch",
        scenario_id="F-R05",
        faults=FaultInjector(deployed_hash_override="0" * 64),
    )
    assert mm_res["blocked_reason"] == "DEPLOYMENT_MISMATCH"

    r_blocked = client.post(
        "/api/v1/replay/batch",
        json={"run_id": str(run2), "expected_cursor": 11, "batch_size": 1, "scenario_id": "F-R05"},
        headers=_auth_headers(subj2, scope_id=scope2, idempotency_key="after-quar"),
    )
    assert r_blocked.status_code == 409
    assert r_blocked.json()["code"] == "PAUSED_UNAVAILABLE"

    r_res = client.post(
        "/api/v1/replay/control",
        json={"run_id": str(run2), "action": "RESOLVE_QUARANTINE", "expected_version": 3, "reason": "Verified DLQ"},
        headers=_auth_headers(subj2, scope_id=scope2, idempotency_key="ctrl-res-quar"),
    )
    assert r_res.status_code == 200, r_res.text
    assert r_res.json()["state"] == "RUNNING"


def test_tc20_terminated_or_expired_scope_blocks_writes_and_reads(p2_env: dict[str, Any]) -> None:
    """TC-20: Terminated or expired session immediately denies reads/writes with 410 SESSION_EXPIRED."""
    client: TestClient = p2_env["client"]
    bootstrap: BootstrapAndAuthService = p2_env["bootstrap"]

    subj, scope_id, run_id = _create_session_and_start_run(client, initial_cursor=10)
    r_term = client.post(f"/api/v1/demo/sessions/{scope_id}/terminate", headers=_auth_headers(subj, scope_id=scope_id))
    assert r_term.status_code == 200

    for method, path, payload in (
        ("GET", f"/api/v1/demo/sessions/{scope_id}", None),
        ("GET", f"/api/v1/replay/{run_id}/status", None),
        ("POST", "/api/v1/replay/batch", {"run_id": str(run_id), "expected_cursor": 10, "batch_size": 1}),
    ):
        headers = _auth_headers(subj, scope_id=scope_id, idempotency_key="after-term")
        resp = client.get(path, headers=headers) if method == "GET" else client.post(path, json=payload, headers=headers)
        assert resp.status_code == 410, f"Expected 410 after terminate on {path}, got {resp.status_code}: {resp.text}"
        assert resp.json()["code"] == "SESSION_EXPIRED"

    # Also test clock-driven expiry on a fresh session.
    subj2, scope2, _ = _create_session_and_start_run(client, initial_cursor=10)
    bootstrap.terminate_or_expire_scope(scope_id=scope2, state="EXPIRED", now=datetime.now(timezone.utc) - timedelta(seconds=10))
    r_exp = client.get(f"/api/v1/demo/sessions/{scope2}", headers=_auth_headers(subj2, scope_id=scope2))
    assert r_exp.status_code == 410
    assert r_exp.json()["code"] == "SESSION_EXPIRED"


def test_tc21_capacity_pause_overbooking_and_slot_release(p2_env: dict[str, Any]) -> None:
    """TC-21 (F-C01): Concurrent REVIEW saturation caps active B(t) and cumulative C(t), pauses PAUSED_CAPACITY, and closing case frees B(t) ONLY."""
    client: TestClient = p2_env["client"]
    db: DatabaseManager = p2_env["db"]
    replay: ReplayAndGovernanceService = p2_env["replay"]
    bootstrap: BootstrapAndAuthService = p2_env["bootstrap"]

    subj, scope_id, run_id = _create_session_and_start_run(
        client, initial_cursor=10, active_review_limit=2, interval_capacity=2
    )
    ctx = bootstrap.resolve_authorized_context(
        authorization=_auth_headers(subj)["Authorization"],
        required_permission="replay.score",
        requested_scope_id=scope_id,
    )
    same_hour_base = datetime(2026, 2, 1, 14, 5, 0, tzinfo=timezone.utc)
    for offset in (11, 12, 13, 14):
        replay.register_custom_event(
            run_id,
            SourceEventSpec(
                source_order=offset,
                source_tx_id=f"tx-rev-{offset}",
                customer_key=f"cust-rev-{offset}",
                amount=950.00,
                unit="IDR",
                event_time=same_hour_base + timedelta(minutes=offset - 10),
                prior_history=(
                    (same_hour_base - timedelta(minutes=30), 1, 900.0),
                    (same_hour_base - timedelta(minutes=20), 2, 920.0),
                    (same_hour_base - timedelta(minutes=10), 3, 940.0),
                ),
            ),
        )

    res = replay.run_batch(
        ctx,
        run_id=run_id,
        expected_cursor=10,
        batch_size=4,
        idempotency_key="f-c01-saturate",
        scenario_id="F-C01",
    )
    assert res["batch_status"] == "PARTIAL_TERMINAL"
    assert res["blocked_reason"] == "PAUSED_CAPACITY"
    assert res["committed_cursor"] == 12
    assert len([x for x in res["items"] if x.get("decision_status") == STATUS_SCORED]) == 2

    # Check active B(t)=2, interval used C(t)=2, and close 1 case -> B(t)=1 & state RUNNING, C(t) stays 2 (non-refundable!).
    first_dec_id = UUID(res["items"][0]["decision_id"])
    closed = replay.close_case_release_slot(
        ctx,
        run_id=run_id,
        decision_id=first_dec_id,
        use_sandbox_checker=True,
        disposition="LEGITIMATE",
        reason="Slot release capacity test",
    )
    assert closed["released"] is True
    assert closed["active_review_count"] == 1
    assert closed["run_state"] == "RUNNING"

    with db.tx_context(purpose="SCOPED_API", scope_id=scope_id, subject=subj) as (conn, _):
        cap_used = conn.execute(
            text("SELECT used FROM fs_private.review_capacity WHERE scope_id = :sid AND run_id = :rid AND interval_start = :istart"),
            {"sid": str(scope_id), "rid": str(run_id), "istart": _utc_hour(same_hour_base)},
        ).scalar_one()
        assert int(cap_used) == 2


def _utc_hour(ts: datetime) -> datetime:
    return ts.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)


def test_tc22_capacity_extension_maker_checker_concurrency_and_caps(p2_env: dict[str, Any]) -> None:
    """TC-22 (API-008): APPLY_CAPACITY_EXTENSION denied; single-use approval, clock unchanged, concurrent double-apply blocked, extension <= 20."""
    client: TestClient = p2_env["client"]
    db: DatabaseManager = p2_env["db"]

    subj, scope_id, run_id = _create_session_and_start_run(client, initial_cursor=10)
    checker_subj = uuid4()
    _promote_scope_and_grant_human(db, scope_id=scope_id, actor_id=checker_subj, role_id=ROLE_R_UUID, granted_by=subj)

    st_before = client.get(f"/api/v1/replay/{run_id}/status", headers=_auth_headers(subj, scope_id=scope_id)).json()
    sim_clock_before = st_before["simulation_clock"]
    with db.tx_context(purpose="SCOPED_API", scope_id=scope_id, subject=subj) as (conn, _):
        istart = conn.execute(
            text("SELECT interval_start FROM fs_private.review_capacity WHERE scope_id = :sid AND run_id = :rid LIMIT 1"),
            {"sid": str(scope_id), "rid": str(run_id)},
        ).scalar_one()

    # Direct client APPLY_CAPACITY_EXTENSION always forbidden!
    r_direct_apply = client.post(
        "/api/v1/replay/control",
        json={"run_id": str(run_id), "action": "APPLY_CAPACITY_EXTENSION", "expected_version": 1},
        headers=_auth_headers(subj, scope_id=scope_id, idempotency_key="cap-dir-apply"),
    )
    assert r_direct_apply.status_code == 403

    # Maker requests +10 capacity extension.
    r_req = client.post(
        "/api/v1/replay/control",
        json={
            "run_id": str(run_id),
            "action": "REQUEST_CAPACITY_EXTENSION",
            "expected_version": 1,
            "interval_start": istart.isoformat(),
            "extension": 10,
            "reason": "Peak review demand",
        },
        headers=_auth_headers(subj, scope_id=scope_id, idempotency_key="cap-req-1"),
    )
    assert r_req.status_code == 200, r_req.text
    cmd_id = r_req.json()["command_id"]
    target_hash = r_req.json()["target_hash"]

    # Plain maker (D) trying to approve without sandbox script fails 403; self-approve as HUMAN also fails 403.
    r_no_perm = client.post(
        "/api/v1/replay/control",
        json={
            "run_id": str(run_id),
            "action": "APPROVE_CAPACITY_EXTENSION",
            "expected_version": 1,
            "command_id": cmd_id,
            "target_hash": target_hash,
            "result": "APPROVED",
            "use_sandbox_checker": False,
        },
        headers=_auth_headers(subj, scope_id=scope_id, idempotency_key="cap-noperm"),
    )
    assert r_no_perm.status_code == 403

    # Checker approves with concurrent double-apply race -> exact 1 increment (+10), second fails 409 VERSION_CONFLICT!
    barrier = threading.Barrier(2)
    cap_res: list[int] = []

    def _approve_worker(idx: int) -> None:
        barrier.wait()
        resp = client.post(
            "/api/v1/replay/control",
            json={
                "run_id": str(run_id),
                "action": "APPROVE_CAPACITY_EXTENSION",
                "expected_version": 1,
                "command_id": cmd_id,
                "target_hash": target_hash,
                "result": "APPROVED",
                "use_sandbox_checker": False,
            },
            headers=_auth_headers(checker_subj, scope_id=scope_id, idempotency_key=f"cap-app-{idx}"),
        )
        cap_res.append(resp.status_code)

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_approve_worker, 1)
        f2 = pool.submit(_approve_worker, 2)
        f1.result()
        f2.result()

    assert sorted(cap_res) == [200, 409], cap_res

    st_after = client.get(f"/api/v1/replay/{run_id}/status", headers=_auth_headers(subj, scope_id=scope_id)).json()
    assert st_after["simulation_clock"] == sim_clock_before

    # Requesting +11 over existing +10 exceeds 20 cumulative limit -> 429 CAPACITY_EXHAUSTED!
    r_over_20 = client.post(
        "/api/v1/replay/control",
        json={
            "run_id": str(run_id),
            "action": "REQUEST_CAPACITY_EXTENSION",
            "expected_version": 2,
            "interval_start": istart.isoformat(),
            "extension": 11,
            "reason": "Exceeds 20 limit",
        },
        headers=_auth_headers(subj, scope_id=scope_id, idempotency_key="cap-req-over20"),
    )
    assert r_over_20.status_code == 429
    assert r_over_20.json()["code"] == "CAPACITY_EXHAUSTED"

    # Retrying REQUEST_CAPACITY_EXTENSION with same key is idempotent (no 500 UniqueViolation); mismatched payload is 409!
    r_cap_replay = client.post(
        "/api/v1/replay/control",
        json={
            "run_id": str(run_id),
            "action": "REQUEST_CAPACITY_EXTENSION",
            "expected_version": 1,
            "interval_start": istart.isoformat(),
            "extension": 10,
            "reason": "Peak review demand",
        },
        headers=_auth_headers(subj, scope_id=scope_id, idempotency_key="cap-req-1"),
    )
    assert r_cap_replay.status_code == 200
    assert r_cap_replay.json()["command_id"] == cmd_id

    r_cap_conflict = client.post(
        "/api/v1/replay/control",
        json={
            "run_id": str(run_id),
            "action": "REQUEST_CAPACITY_EXTENSION",
            "expected_version": 1,
            "interval_start": istart.isoformat(),
            "extension": 9,
            "reason": "Mismatched extension",
        },
        headers=_auth_headers(subj, scope_id=scope_id, idempotency_key="cap-req-1"),
    )
    assert r_cap_conflict.status_code == 409


def test_tc23_reconcile_ledger_parity_and_audit_immutability(p2_env: dict[str, Any]) -> None:
    """TC-23 (IS-14): Balanced transactions == decisions == audit_logs ledger and append-only triggers reject UPDATE/DELETE."""
    client: TestClient = p2_env["client"]
    db: DatabaseManager = p2_env["db"]
    replay: ReplayAndGovernanceService = p2_env["replay"]
    bootstrap: BootstrapAndAuthService = p2_env["bootstrap"]

    subj, scope_id, run_id = _create_session_and_start_run(client, initial_cursor=10)
    r_b = client.post(
        "/api/v1/replay/batch",
        json={"run_id": str(run_id), "expected_cursor": 10, "batch_size": 4, "scenario_id": "F-R01"},
        headers=_auth_headers(subj, scope_id=scope_id, idempotency_key="tc23-b1"),
    )
    assert r_b.status_code == 200

    ctx = bootstrap.resolve_authorized_context(
        authorization=_auth_headers(subj)["Authorization"],
        required_permission="replay.read",
        requested_scope_id=scope_id,
    )
    ledger = replay.reconcile_ledger(ctx, run_id=run_id)
    assert ledger["transactions"] == 4
    assert ledger["decisions"] == 4
    assert ledger["audit_committed"] == 4
    assert ledger["balanced"] is True

    # Under SCOPED_API context, UPDATE and DELETE on append-only tables (including approvals & usage_metrics) fail at DB trigger!
    for bad_sql in (
        "UPDATE fs_private.audit_logs SET action = 'TAMPERED' WHERE scope_id = :sid",
        "DELETE FROM fs_private.audit_logs WHERE scope_id = :sid",
        "UPDATE fs_private.decisions SET action = 'APPROVE' WHERE scope_id = :sid",
        "DELETE FROM fs_private.decisions WHERE scope_id = :sid",
        "UPDATE fs_private.approvals SET result = 'REJECTED' WHERE scope_id = :sid",
        "DELETE FROM fs_private.approvals WHERE scope_id = :sid",
        "UPDATE fs_private.usage_metrics SET value = 0 WHERE scope_id = :sid",
        "DELETE FROM fs_private.usage_metrics WHERE scope_id = :sid",
    ):
        with db.tx_context(purpose="SCOPED_API", scope_id=scope_id, subject=subj) as (conn, _):
            with pytest.raises(DBAPIError):
                conn.execute(text(bad_sql), {"sid": str(scope_id)})


def test_tc24_quota_overrun_late_settlement_and_expiry(p2_env: dict[str, Any]) -> None:
    """TC-24 (F-A01..A03, FSC-02): Reserve 5 -> actual 12 records overrun=7; late rev 2 actual 15 applies delta=+3; duplicate rev idempotent; expiry returns unused."""
    db: DatabaseManager = p2_env["db"]
    now = datetime(2026, 2, 1, 8, 0, 0, tzinfo=timezone.utc)
    period = now.replace(hour=0, minute=0, second=0, microsecond=0)

    with db.tx_context(purpose="GLOBAL_SETTLEMENT") as (conn, tracker):
        ensure_counter(
            conn,
            resource="provider_units",
            period_start=period,
            scope_key="global",
            limit_value=Decimal("100"),
            reconciled_at=now,
        )
        r1 = reserve_quota(conn, LockOrderTracker(),
            scope_id=None,
            operation="TC-24",
            resource="provider_units",
            period_start=period,
            scope_key="global",
            amount=Decimal("5"),
            now=now,
        )
        s1 = settle_reservation(conn, LockOrderTracker(),
            reservation_id=r1.reservation_id,
            actual_consumed=Decimal("12"),
            observation_revision=1,
            source="provider_bill_v1",
        )
        assert s1.overrun == Decimal("7")
        assert s1.delta_applied == Decimal("12")

        # Late revision 2 reports 15 -> applies ONLY +3 delta!
        s2 = settle_reservation(conn, LockOrderTracker(),
            reservation_id=r1.reservation_id,
            actual_consumed=Decimal("15"),
            observation_revision=2,
            source="provider_bill_v2",
        )
        assert s2.overrun == Decimal("10")
        assert s2.delta_applied == Decimal("3")

        # Replaying observation_revision=2 is idempotent (duplicate=True, delta_applied=0)!
        s2_dup = settle_reservation(conn, LockOrderTracker(),
            reservation_id=r1.reservation_id,
            actual_consumed=Decimal("15"),
            observation_revision=2,
            source="provider_bill_v2",
        )
        assert s2_dup.duplicate is True
        assert s2_dup.delta_applied == Decimal("0")

        # Second reservation reserved=10 -> expired cleanly -> returns all 10 unused from reserved.
        r2 = reserve_quota(conn, LockOrderTracker(),
            scope_id=None,
            operation="TC-24-EXP",
            resource="provider_units",
            period_start=period,
            scope_key="global",
            amount=Decimal("10"),
            ttl_seconds=5,
            now=now,
        )
        exp_receipt = expire_reservation(conn, LockOrderTracker(), reservation_id=r2.reservation_id)
        assert exp_receipt.state == "EXPIRED"

        cnt = conn.execute(
            text("SELECT used, reserved FROM fs_private.quota_counters WHERE resource = 'provider_units' AND period_start = :p"),
            {"p": period},
        ).mappings().one()
        assert Decimal(str(cnt["used"])) == Decimal("25")  # 15 settled + 10 conservative provisional debit
        assert Decimal(str(cnt["reserved"])) == Decimal("0")


def test_tc25_quota_thresholds_59_60_79_80_90_100_and_stale(p2_env: dict[str, Any]) -> None:
    """TC-25 (F-A04): Threshold boundary matrix 59/60/79/80/90/100% + >24h stale fail-closed + GET /api/v1/system/quota."""
    now = datetime(2026, 2, 1, 10, 0, 0, tzinfo=timezone.utc)
    expected = [
        (Decimal("59"), "NORMAL", True, True, True),
        (Decimal("60"), "WARNING", True, False, True),
        (Decimal("79"), "WARNING", True, False, True),
        (Decimal("80"), "COSTLY_DENIED", False, False, True),
        (Decimal("90"), "READ_ONLY_LIMITED", False, False, True),
        (Decimal("100"), "STATIC_ONLY", False, False, False),
    ]
    for used_val, band, allow_costly, allow_heavy, allow_read in expected:
        st = evaluate_threshold_band(
            used=used_val,
            reserved=Decimal("0"),
            limit_value=Decimal("100"),
            reconciled_at=now - timedelta(minutes=10),
            now=now,
        )
        assert st.band == band
        assert st.allow_costly is allow_costly
        assert st.allow_heavy_export is allow_heavy
        assert st.allow_bounded_read is allow_read

    stale = evaluate_threshold_band(
        used=Decimal("10"),
        reserved=Decimal("0"),
        limit_value=Decimal("100"),
        reconciled_at=now - timedelta(hours=25),
        now=now,
    )
    assert stale.band == "STALE_OR_UNKNOWN"
    assert stale.allow_costly is False
    assert stale.stale_or_unknown is True

    # Live DB reservation at 80% projected threshold fails closed!
    db: DatabaseManager = p2_env["db"]
    period = now.replace(hour=0, minute=0, second=0, microsecond=0)
    with db.tx_context(purpose="GLOBAL_SETTLEMENT") as (conn, tracker):
        ensure_counter(conn, resource="heavy_op", period_start=period, scope_key="global", limit_value=Decimal("100"), reconciled_at=now)
        conn.execute(text("UPDATE fs_private.quota_counters SET used = 79 WHERE resource = 'heavy_op' AND period_start = :p"), {"p": period})
        with pytest.raises(ApiError) as quota_exc:
            reserve_quota(
                conn,
                tracker,
                scope_id=None,
                operation="HEAVY",
                resource="heavy_op",
                period_start=period,
                scope_key="global",
                amount=Decimal("2"),
                now=now,
            )
        assert quota_exc.value.status_code == 429

    # API-091 GET /api/v1/system/quota fails closed 503 when today's counters are missing, then returns 200 after replay/session!
    client: TestClient = p2_env["client"]
    subj, scope_id, _ = _create_session_and_start_run(client)
    q_resp = client.get("/api/v1/system/quota", headers=_auth_headers(subj, scope_id=scope_id))
    assert q_resp.status_code == 200
    assert any(c["resource"] == "demo_admissions" for c in q_resp.json()["counters"])

    with db.tx_context(purpose="SYSTEM_CLEANUP") as (conn, _):
        conn.execute(text("DELETE FROM fs_private.usage_metrics"))
        conn.execute(text("DELETE FROM fs_private.quota_reservations"))
        conn.execute(text("DELETE FROM fs_private.quota_counters"))
    q_missing = client.get("/api/v1/system/quota", headers=_auth_headers(subj, scope_id=scope_id))
    assert q_missing.status_code == 503
    assert q_missing.json()["code"] == "QUOTA_UNAVAILABLE_STALE"


def test_tc26_canonical_lock_order_trace_and_reverse_rejection() -> None:
    """TC-26 (§36): Monotonic Class 1->7 & ascending key order pass; any inversion or descending key raises LockOrderViolationError."""
    tracker = LockOrderTracker()
    tracker.acquire(LockClass.GLOBAL_QUOTA, "a")
    tracker.acquire(LockClass.SCOPED_QUOTA, "a")
    tracker.acquire(LockClass.PRINCIPAL_SCOPE, "scope:1")
    tracker.acquire(LockClass.RUN_LEASE_IDEMP, "cmd:1")
    tracker.acquire(LockClass.RUN_LEASE_IDEMP, "idemp:1")
    tracker.acquire(LockClass.RUN_LEASE_IDEMP, "lease:1")
    tracker.acquire(LockClass.RUN_LEASE_IDEMP, "run:1")
    tracker.acquire(LockClass.CAPACITY_APPROVAL, "cap:1")
    tracker.acquire(LockClass.FEATURE_KEY, "feat:1")
    tracker.acquire(LockClass.BUSINESS_AUDIT_OUTBOX, "outbox:1")
    assert [c for c, _ in tracker.acquired] == [1, 2, 3, 4, 4, 4, 4, 5, 6, 7]

    with pytest.raises(LockOrderViolationError):
        tracker.acquire(LockClass.SCOPED_QUOTA, "backwards")

    same_cls = LockOrderTracker()
    same_cls.acquire(LockClass.RUN_LEASE_IDEMP, "run:b")
    with pytest.raises(LockOrderViolationError):
        same_cls.acquire(LockClass.RUN_LEASE_IDEMP, "lease:a")


def test_tc27_forced_serialization_40001_retry_and_real_collision(p2_env: dict[str, Any]) -> None:
    """TC-27: DatabaseManager.run_with_serialization_retry retries SQLSTATE 40001 cleanly on synthetic + real Postgres REPEATABLE READ collision."""
    db: DatabaseManager = p2_env["db"]

    class _FakeOrig:
        pgcode = "40001"

    attempts_seen = 0

    def _flaky_fn(_attempt: int) -> str:
        nonlocal attempts_seen
        attempts_seen += 1
        if attempts_seen < 3:
            raise DBAPIError("SELECT 1", {}, _FakeOrig())
        return "RECOVERED_40001"

    out, used_attempts = db.run_with_serialization_retry(_flaky_fn, max_attempts=4, base_backoff_s=0.005)
    assert out == "RECOVERED_40001"
    assert used_attempts == 3

    # Prove real PostgreSQL REPEATABLE READ concurrent UPDATE triggers SQLSTATE 40001 and recovers cleanly!
    period = datetime(2026, 2, 1, 0, 0, 0, tzinfo=timezone.utc)
    with db.tx_context(purpose="GLOBAL_SETTLEMENT") as (conn, _):
        ensure_counter(conn, resource="rr_test", period_start=period, scope_key="global", limit_value=Decimal("100"))

    tx1_started = threading.Event()
    tx2_committed = threading.Event()
    rr_outcomes: list[tuple[str, int]] = []

    def _writer_one() -> None:
        def _op(_attempt: int) -> str:
            with db.tx_context(purpose="GLOBAL_SETTLEMENT", isolation_level="REPEATABLE READ") as (conn, _):
                val = conn.execute(
                    text("SELECT used FROM fs_private.quota_counters WHERE resource = 'rr_test' AND period_start = :p"),
                    {"p": period},
                ).scalar_one()
                tx1_started.set()
                tx2_committed.wait(timeout=3.0)
                conn.execute(
                    text("UPDATE fs_private.quota_counters SET used = used + 1 WHERE resource = 'rr_test' AND period_start = :p"),
                    {"p": period},
                )
                return str(val)

        res, tries = db.run_with_serialization_retry(_op, max_attempts=4, base_backoff_s=0.01)
        rr_outcomes.append((res, tries))

    def _writer_two() -> None:
        tx1_started.wait(timeout=3.0)
        with db.tx_context(purpose="GLOBAL_SETTLEMENT", isolation_level="REPEATABLE READ") as (conn, _):
            conn.execute(
                text("UPDATE fs_private.quota_counters SET used = used + 1 WHERE resource = 'rr_test' AND period_start = :p"),
                {"p": period},
            )
        tx2_committed.set()

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_writer_one)
        f2 = pool.submit(_writer_two)
        f1.result()
        f2.result()

    assert len(rr_outcomes) == 1
    assert rr_outcomes[0][1] >= 2  # Writer 1 collided with 40001 on attempt 1 and succeeded cleanly on retry!


def test_tc28_bounded_fk_safe_scope_teardown_and_reservation_guard(p2_env: dict[str, Any]) -> None:
    """TC-28: purge_scope_fk_safe refuses unsettled RESERVED reservations and deletes all child rows cleanly with batch_limit=2."""
    client: TestClient = p2_env["client"]
    db: DatabaseManager = p2_env["db"]
    bootstrap: BootstrapAndAuthService = p2_env["bootstrap"]

    subj, scope_id, run_id = _create_session_and_start_run(client, initial_cursor=10)
    res_b = client.post(
        "/api/v1/replay/batch",
        json={"run_id": str(run_id), "expected_cursor": 10, "batch_size": 3, "scenario_id": "F-R01"},
        headers=_auth_headers(subj, scope_id=scope_id, idempotency_key="tc28-b1"),
    )
    assert res_b.status_code == 200

    # Insert an unsettled RESERVED reservation -> purge_scope_fk_safe MUST refuse 409!
    now = datetime.now(timezone.utc)
    period = now.replace(hour=0, minute=0, second=0, microsecond=0)
    with db.tx_context(purpose="SYSTEM_CLEANUP", scope_id=scope_id) as (conn, tracker):
        ensure_counter(conn, resource="teardown_guard", period_start=period, scope_key=str(scope_id), limit_value=Decimal("10"))
        res = reserve_quota(
            conn,
            tracker,
            scope_id=scope_id,
            replay_id=run_id,
            request_id=None,
            operation="TC-28",
            resource="teardown_guard",
            period_start=period,
            scope_key=str(scope_id),
            amount=Decimal("2"),
            now=now,
        )

    with pytest.raises(ApiError) as guard_exc:
        bootstrap.purge_scope_fk_safe(scope_id=scope_id, batch_limit=2)
    assert guard_exc.value.status_code == 409

    # Settle reservation cleanly, then run bounded FK-safe teardown with batch_limit=2 across all 30+ tables!
    with db.tx_context(purpose="SYSTEM_CLEANUP", scope_id=scope_id) as (conn, tracker):
        settle_reservation(
            conn,
            tracker,
            reservation_id=res.reservation_id,
            actual_consumed=Decimal("2"),
            observation_revision=1,
            source="tc28_settled",
        )

    # Also test self-FK activation chains (M2 -> M1) purged cleanly with batch_limit=1 (finding-05)!
    maker2 = subj
    checker2 = uuid4()
    _promote_scope_and_grant_human(db, scope_id=scope_id, actor_id=maker2, role_id=ROLE_F_UUID, granted_by=subj)
    _promote_scope_and_grant_human(db, scope_id=scope_id, actor_id=checker2, role_id=ROLE_R_UUID, granted_by=subj)
    replay_svc: ReplayAndGovernanceService = p2_env["replay"]
    ctx_mk = bootstrap.resolve_authorized_context(
        authorization=_auth_headers(maker2)["Authorization"],
        required_permission="policies.create",
        requested_scope_id=scope_id,
    )
    pv2 = replay_svc.submit_policy_version(ctx_mk, name="purge-chain-pol", config={"k": 1})
    client.post(
        f"/api/v1/policies/{pv2['policy_version_id']}/approve",
        json={"target_revision": 1, "target_hash": pv2["target_hash"], "result": "APPROVED", "reason": "Approve chain pol"},
        headers=_auth_headers(checker2, scope_id=scope_id),
    )
    bnd2 = replay_svc.stage_release_bundle(ctx_mk, policy_version_id=UUID(pv2["policy_version_id"]))
    assert (
        client.post(
            f"/api/v1/local/models/{bnd2['bundle_id']}/approve",
            json={
                "target_revision": 1,
                "target_hash": bnd2["content_hash"],
                "result": "APPROVED",
                "reason": "Promote M2 over M1",
                "expected_pointer_revision": 1,
            },
            headers=_auth_headers(checker2, scope_id=scope_id),
        ).status_code
        == 200
    )

    summary = bootstrap.purge_scope_fk_safe(scope_id=scope_id, batch_limit=1)
    assert summary["scopes"] == 1
    assert summary["model_activations"] == 2
    assert summary["policy_activations"] == 2
    assert summary["transactions"] == 3
    assert summary["decisions"] == 3
    assert summary["sandbox_checkers"] == 1

    with db.tx_context(purpose="SYSTEM_CLEANUP") as (conn, _):
        assert conn.execute(text("SELECT count(*) FROM fs_private.scopes WHERE id = :s"), {"s": str(scope_id)}).scalar_one() == 0
        assert conn.execute(text("SELECT count(*) FROM fs_private.transactions WHERE scope_id = :s"), {"s": str(scope_id)}).scalar_one() == 0
