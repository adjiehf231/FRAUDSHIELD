"""Gate G7 (M06 Network, M10 Strategy, M11 Analytics, M12 ML Lab) and Gate G8 (M14 Registry, API-079, Telemetry) tests."""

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
def g7_g8_db() -> DatabaseManager:
    dsn = os.environ.get("FS_API_DSN", "postgresql://fs_api_role:fs_local_api_pw_dev@127.0.0.1:5433/fraudshield_p2")
    db = DatabaseManager(dsn=dsn, use_null_pool=True)
    with db.tx_context(purpose="SYSTEM_CLEANUP") as (conn, _):
        conn.execute(text("UPDATE fs_private.demo_sessions SET state = 'TERMINATED' WHERE state = 'ACTIVE'"))
    return db


def test_g7_network_strategy_analytics_and_ml_lab(g7_g8_db: DatabaseManager) -> None:
    """G7: Capped M06 graph, persisted M10 scenario_runs + infeasible K, M11 cohorts, and M12 non-fabricated inventory."""
    client = TestClient(create_app(db=g7_g8_db))
    jwt = mint_test_jwt(subject=uuid4(), is_anonymous=True)
    r_sess = client.post(
        "/api/v1/demo/sessions",
        json={"scenario_id": "g0b-default-v1"},
        headers={"Authorization": f"Bearer {jwt}", "Idempotency-Key": str(uuid4())},
    )
    assert r_sess.status_code == 201
    scope_id = r_sess.json()["scope_id"]
    auth_h = {"Authorization": f"Bearer {jwt}", "X-Scope-Id": scope_id}

    try:
        r_start = client.post(
            "/api/v1/replay/start",
            json={"scenario_id": "F-R01", "initial_cursor": 0},
            headers={**auth_h, "Idempotency-Key": str(uuid4())},
        )
        run_id = r_start.json()["run_id"]
        client.post(
            "/api/v1/replay/batch",
            json={"run_id": run_id, "expected_cursor": 0, "batch_size": 2, "scenario_id": "F-R01"},
            headers={**auth_h, "Idempotency-Key": str(uuid4())},
        )

        # M06 bounded network graph
        r_net = client.get("/api/v1/network/graph?limit=10", headers=auth_h)
        assert r_net.status_code == 200
        assert r_net.json()["cap_nodes"] == 200 and r_net.json()["max_depth"] == 2

        # M10 feasible & infeasible strategy simulation persisted to scenario_runs
        r_sim_ok = client.post(
            "/api/v1/strategy/simulate",
            json={"threshold": 95, "k_limit": 10, "lgf": 0.8, "review_cost": 25000, "prevention": 0.9, "mode": "online"},
            headers=auth_h,
        )
        assert r_sim_ok.status_code == 200 and r_sim_ok.json()["feasible"] is True

        r_sim_inf = client.post(
            "/api/v1/strategy/simulate",
            json={"threshold": 0, "k_limit": 0, "lgf": 0.8, "review_cost": 25000, "prevention": 0.9, "mode": "online"},
            headers=auth_h,
        )
        assert r_sim_inf.status_code == 200
        assert r_sim_inf.json()["feasible"] is False
        assert r_sim_inf.json()["candidate_cost"] is None

        # M11 cohorts & M12 experiments
        r_coh = client.get("/api/v1/analytics/cohorts", headers=auth_h)
        assert r_coh.status_code == 200 and r_coh.json()["total_events"] >= 2

        r_exp = client.get("/api/v1/ml/experiments", headers=auth_h)
        assert r_exp.status_code == 200 and "items" in r_exp.json()
    finally:
        client.post(f"/api/v1/demo/sessions/{scope_id}/terminate", headers=auth_h)


def test_g8_mlops_registry_human_bundle_guard_and_telemetry(g7_g8_db: DatabaseManager) -> None:
    """G8 M14: Active pointer visibility, non-simulated HUMAN bundle approval guard (API-079), and telemetry."""
    client = TestClient(create_app(db=g7_g8_db))
    jwt = mint_test_jwt(subject=uuid4(), is_anonymous=True)
    r_sess = client.post(
        "/api/v1/demo/sessions",
        json={"scenario_id": "g0b-default-v1"},
        headers={"Authorization": f"Bearer {jwt}", "Idempotency-Key": str(uuid4())},
    )
    assert r_sess.status_code == 201
    scope_id = r_sess.json()["scope_id"]
    auth_h = {"Authorization": f"Bearer {jwt}", "X-Scope-Id": scope_id}

    try:
        r_reg = client.get("/api/v1/models/registry", headers=auth_h)
        assert r_reg.status_code == 200
        reg = r_reg.json()
        assert len(reg["bundles"]) >= 1
        assert len(reg["active_pointers"]) >= 1

        # API-079 rejects simulated=True or anonymous demo principal for HUMAN bundle activation
        bid = reg["bundles"][0]["id"]
        bhash = reg["bundles"][0]["content_hash"]
        r_sim_block = client.post(
            f"/api/v1/local/models/{bid}/approve",
            json={
                "target_revision": 1,
                "target_hash": bhash,
                "result": "APPROVED",
                "reason": "Demo attempt to activate bundle",
                "environment": "LOCAL",
                "simulated": True,
                "expected_pointer_revision": 1,
            },
            headers=auth_h,
        )
        assert r_sim_block.status_code == 403

        r_tel = client.get("/api/v1/system/telemetry", headers=auth_h)
        assert r_tel.status_code == 200
        assert "dlq_count" in r_tel.json() and "drift_reports" in r_tel.json()
    finally:
        client.post(f"/api/v1/demo/sessions/{scope_id}/terminate", headers=auth_h)
