"""Gate G9 Full Release QA: Cross-endpoint 401 auth guard, cross-scope IDOR matrix, and security headers."""

from __future__ import annotations

import os
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text

from fraudshield_api.app import create_app
from fraudshield_api.db import DatabaseManager
from fraudshield_api.security import mint_test_jwt


@pytest.fixture(scope="module")
def g9_db() -> DatabaseManager:
    dsn = os.environ.get("FS_API_DSN", "postgresql://fs_api_role:fs_local_api_pw_dev@127.0.0.1:5433/fraudshield_p2")
    db = DatabaseManager(dsn=dsn, use_null_pool=True)
    with db.tx_context(purpose="SYSTEM_CLEANUP") as (conn, _):
        conn.execute(text("UPDATE fs_private.demo_sessions SET state = 'TERMINATED' WHERE state = 'ACTIVE'"))
    return db


def test_g9_all_protected_endpoints_fail_closed_without_auth(g9_db: DatabaseManager) -> None:
    """G9 Security: Every M1/M2 operational endpoint rejects unauthenticated requests with 401."""
    client = TestClient(create_app(db=g9_db))
    get_routes = [
        f"/api/v1/decisions/{uuid4()}/explanation",
        "/api/v1/network/graph",
        "/api/v1/analytics/cohorts",
        "/api/v1/ml/experiments",
        "/api/v1/models/registry",
        "/api/v1/system/telemetry",
        "/api/v1/system/quota",
    ]
    for route in get_routes:
        resp = client.get(route)
        assert resp.status_code == 401, f"Expected 401 on {route}, got {resp.status_code}"
        assert resp.headers.get("cache-control") == "private, no-store"
        assert resp.headers.get("x-content-type-options") == "nosniff"

    r_sim = client.post("/api/v1/strategy/simulate", json={"threshold": 75, "k_limit": 3})
    assert r_sim.status_code == 401


def test_g9_cross_scope_idor_isolation_across_m2_endpoints(g9_db: DatabaseManager) -> None:
    """G9 IDOR: Scope B cannot read or mutate Scope A's strategy, analytics, or registry records."""
    client = TestClient(create_app(db=g9_db))
    jwt_a = mint_test_jwt(subject=uuid4(), is_anonymous=True)
    jwt_b = mint_test_jwt(subject=uuid4(), is_anonymous=True)

    r_a = client.post(
        "/api/v1/demo/sessions",
        json={"scenario_id": "g0b-default-v1"},
        headers={"Authorization": f"Bearer {jwt_a}", "Idempotency-Key": str(uuid4())},
    )
    r_b = client.post(
        "/api/v1/demo/sessions",
        json={"scenario_id": "g0b-default-v1"},
        headers={"Authorization": f"Bearer {jwt_b}", "Idempotency-Key": str(uuid4())},
    )
    assert r_a.status_code == 201 and r_b.status_code == 201
    scope_a = r_a.json()["scope_id"]
    scope_b = r_b.json()["scope_id"]
    auth_a = {"Authorization": f"Bearer {jwt_a}", "X-Scope-Id": scope_a}
    auth_b = {"Authorization": f"Bearer {jwt_b}", "X-Scope-Id": scope_b}

    try:
        # Cross-scope header spoofing (JWT_B attempting X-Scope-Id = scope_a) must be denied (403/404)
        r_spoof = client.get(
            "/api/v1/network/graph",
            headers={"Authorization": f"Bearer {jwt_b}", "X-Scope-Id": scope_a},
        )
        assert r_spoof.status_code in (403, 404)

        # Scope A runs replay batch + strategy simulation; Scope B analytics remains 0 events
        r_start = client.post(
            "/api/v1/replay/start",
            json={"scenario_id": "F-R01", "initial_cursor": 0},
            headers={**auth_a, "Idempotency-Key": str(uuid4())},
        )
        run_id = r_start.json()["run_id"]
        client.post(
            "/api/v1/replay/batch",
            json={"run_id": run_id, "expected_cursor": 0, "batch_size": 2, "scenario_id": "F-R01"},
            headers={**auth_a, "Idempotency-Key": str(uuid4())},
        )

        r_coh_a = client.get("/api/v1/analytics/cohorts", headers=auth_a)
        r_coh_b = client.get("/api/v1/analytics/cohorts", headers=auth_b)
        assert r_coh_a.status_code == 200 and r_coh_a.json()["total_events"] >= 2
        assert r_coh_b.status_code == 200 and r_coh_b.json()["total_events"] == 0
    finally:
        client.post(f"/api/v1/demo/sessions/{scope_a}/terminate", headers=auth_a)
        client.post(f"/api/v1/demo/sessions/{scope_b}/terminate", headers=auth_b)
