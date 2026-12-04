"""G0b P3 local preparation tests: pg8000 + NullPool parity, Vercel ASGI entrypoint, and bundle budget."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal
import os
from pathlib import Path
import sys
import threading
from typing import Any, Iterator
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.pool import NullPool

ROOT = Path(__file__).resolve().parents[2]
for rel in ("packages/domain", "packages/features", "services/api", "."):
    candidate = str(ROOT / rel)
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from api.index import create_vercel_app  # noqa: E402
from fraudshield_api.accounting import ensure_counter  # noqa: E402
from fraudshield_api.db import DatabaseManager, _extract_pgcode, _normalize_dsn_and_connect_args  # noqa: E402
from fraudshield_api.security import BootstrapAndAuthService, mint_test_jwt  # noqa: E402
from tests.integration.test_g0b_p2_postgres import _reset_live_state  # noqa: E402

PG8000_API_DSN = "postgresql+pg8000://fs_api_role:fs_local_api_pw_dev@127.0.0.1:5433/fraudshield_p2"


@pytest.fixture()
def p3_pg8000_db() -> Iterator[DatabaseManager]:
    db = DatabaseManager(dsn=PG8000_API_DSN, use_null_pool=True)
    _reset_live_state(db)
    try:
        yield db
    finally:
        _reset_live_state(db)
        db.engine.dispose()


def test_p3_dsn_normalization_nullpool_and_pg8000_40001_extraction(p3_pg8000_db: DatabaseManager) -> None:
    """Verify pg8000 NullPool, SSL query arg normalization, and pg8000 SQLSTATE 40001 retry extraction."""
    assert isinstance(p3_pg8000_db.engine.pool, NullPool)

    clean_dsn, cargs = _normalize_dsn_and_connect_args(
        "postgresql+pg8000://u:p@aws-0-ap-southeast-1.pooler.supabase.com:6543/postgres?sslmode=verify-full"
    )
    assert "sslmode" not in clean_dsn
    assert "ssl_context" in cargs

    class _Pg8000Orig:
        args = ({"S": "ERROR", "C": "40001", "M": "could not serialize access"},)

    assert _extract_pgcode(DBAPIError("SELECT 1", {}, _Pg8000Orig())) == "40001"

    # Real REPEATABLE READ concurrent UPDATE collision under pg8000 driver retries cleanly!
    period = datetime(2026, 2, 2, 0, 0, 0, tzinfo=timezone.utc)
    with p3_pg8000_db.tx_context(purpose="GLOBAL_SETTLEMENT") as (conn, _):
        ensure_counter(conn, resource="pg8000_rr", period_start=period, scope_key="global", limit_value=Decimal("50"))

    tx1_ready = threading.Event()
    tx2_done = threading.Event()
    tries_seen: list[int] = []

    def _w1() -> None:
        def _op(_attempt: int) -> str:
            with p3_pg8000_db.tx_context(purpose="GLOBAL_SETTLEMENT", isolation_level="REPEATABLE READ") as (conn, _):
                val = conn.execute(
                    text("SELECT used FROM fs_private.quota_counters WHERE resource = 'pg8000_rr' AND period_start = :p"),
                    {"p": period},
                ).scalar_one()
                tx1_ready.set()
                tx2_done.wait(timeout=3.0)
                conn.execute(
                    text("UPDATE fs_private.quota_counters SET used = used + 1 WHERE resource = 'pg8000_rr' AND period_start = :p"),
                    {"p": period},
                )
                return str(val)

        _, used_attempts = p3_pg8000_db.run_with_serialization_retry(_op, max_attempts=4, base_backoff_s=0.01)
        tries_seen.append(used_attempts)

    def _w2() -> None:
        tx1_ready.wait(timeout=3.0)
        with p3_pg8000_db.tx_context(purpose="GLOBAL_SETTLEMENT", isolation_level="REPEATABLE READ") as (conn, _):
            conn.execute(
                text("UPDATE fs_private.quota_counters SET used = used + 1 WHERE resource = 'pg8000_rr' AND period_start = :p"),
                {"p": period},
            )
        tx2_done.set()

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_w1)
        f2 = pool.submit(_w2)
        f1.result()
        f2.result()

    assert tries_seen == [2] or tries_seen[0] >= 2


def test_p3_vercel_entrypoint_full_lifecycle_over_pg8000(p3_pg8000_db: DatabaseManager) -> None:
    """Exercise full P1/P2/P3 vertical slice via Vercel api/index.py backed by pg8000 + NullPool + Postgres 16."""
    app = create_vercel_app(dsn=PG8000_API_DSN)
    client = TestClient(app, raise_server_exceptions=False)
    subj = uuid4()
    tok = mint_test_jwt(subject=subj, is_anonymous=True)

    # 1. P3 serving endpoints (/health + /local/poc/score)
    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"
    assert h.json()["db_bound"] is True
    assert h.json()["training_executed"] is False

    sc = client.post(
        "/local/poc/score",
        json={"features": {"amount": 99999.0, "prior_count_24h": 2}, "review_slots_available": 1},
    )
    assert sc.status_code == 200, sc.text
    assert sc.json()["action"] in {"APPROVE", "VERIFY", "REVIEW", "DECLINE"}

    # 2. Full API-005 -> API-007 -> API-010 -> API-012 -> API-091 -> API-009 over pg8000!
    boot = client.post(
        "/api/v1/demo/sessions",
        json={"scenario_id": "F-R01"},
        headers={"Authorization": f"Bearer {tok}", "Idempotency-Key": "p3-boot-1"},
    )
    assert boot.status_code == 201, boot.text
    scope_id = boot.json()["scope_id"]

    start = client.post(
        "/api/v1/replay/start",
        json={"scenario_id": "F-R01", "initial_cursor": 10},
        headers={"Authorization": f"Bearer {tok}", "X-Scope-Id": scope_id, "Idempotency-Key": "p3-start-1"},
    )
    assert start.status_code == 200, start.text
    run_id = start.json()["run_id"]

    batch = client.post(
        "/api/v1/replay/batch",
        json={"run_id": run_id, "expected_cursor": 10, "batch_size": 3, "scenario_id": "F-R01"},
        headers={"Authorization": f"Bearer {tok}", "X-Scope-Id": scope_id, "Idempotency-Key": "p3-batch-1"},
    )
    assert batch.status_code == 200, batch.text
    assert batch.json()["committed_cursor"] == 13

    # Verify API-013 under pg8000 extended protocol both with and without optional run_id filter (avoid 42P18).
    tx_filtered = client.get(
        f"/api/v1/transactions?run_id={run_id}&after_order=0&limit=10",
        headers={"Authorization": f"Bearer {tok}", "X-Scope-Id": scope_id},
    )
    assert tx_filtered.status_code == 200 and len(tx_filtered.json()["items"]) == 3
    tx_all = client.get(
        "/api/v1/transactions?after_order=0&limit=10",
        headers={"Authorization": f"Bearer {tok}", "X-Scope-Id": scope_id},
    )
    assert tx_all.status_code == 200 and len(tx_all.json()["items"]) == 3

    quota = client.get(
        "/api/v1/system/quota",
        headers={"Authorization": f"Bearer {tok}", "X-Scope-Id": scope_id},
    )
    assert quota.status_code == 200

    term = client.post(
        f"/api/v1/demo/sessions/{scope_id}/terminate",
        headers={"Authorization": f"Bearer {tok}", "X-Scope-Id": scope_id},
    )
    assert term.status_code == 200

    # Pooled NullPool cleanup parity check.
    BootstrapAndAuthService(p3_pg8000_db).purge_scope_fk_safe(scope_id=scope_id)


def test_p3_vercel_fail_closed_and_bundle_source_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify non-LOCAL startup without DSN fails closed and non-ignored runtime source fits comfortably under Vercel budget."""
    monkeypatch.setenv("FS_RUNTIME_MODE", "PUBLIC")
    monkeypatch.delenv("FS_API_DSN", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("FS_P3_SERVING_ONLY", raising=False)

    with pytest.raises(RuntimeError):
        create_vercel_app()

    # Explicit P3 serving-only smoke allows /health + /local/poc/score while /api/v1/* fails closed 503.
    smoke_app = create_vercel_app(serving_only=True)
    smoke_client = TestClient(smoke_app)
    assert smoke_client.get("/health").json()["db_bound"] is False
    bad_api = smoke_client.post("/api/v1/demo/sessions", json={"scenario_id": "F-R01"})
    assert bad_api.status_code == 503
    assert bad_api.json()["code"] == "DB_NOT_CONFIGURED"
    assert bad_api.headers["cache-control"] == "private, no-store"

    # Measure shipped project runtime source files (matching .vercelignore inclusions).
    shipped_roots = [
        ROOT / "api",
        ROOT / "packages" / "domain",
        ROOT / "packages" / "features",
        ROOT / "services" / "api" / "fraudshield_serving",
        ROOT / "services" / "api" / "fraudshield_api",
        ROOT / "artifacts" / "manifests" / "g0b_poc_two_tree_v1",
    ]
    src_bytes = 0
    for base in shipped_roots:
        for fp in base.rglob("*"):
            if fp.is_file() and "__pycache__" not in fp.parts and fp.suffix not in {".pyc", ".pyo"}:
                src_bytes += fp.stat().st_size
    assert src_bytes < 5 * 1024 * 1024  # < 5 MiB source payload + 207.03 MiB Linux wheels << 250 MB Vercel cap

    root_pkgs = [
        ln.strip()
        for ln in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    vercel_pkgs = [
        ln.strip()
        for ln in (ROOT / "services" / "api" / "requirements-p3-vercel.txt").read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    assert root_pkgs == vercel_pkgs

    vercel_cfg = (ROOT / "vercel.json").read_text(encoding="utf-8")
    assert '"sin1"' in vercel_cfg
    assert '"rewrites"' not in vercel_cfg
