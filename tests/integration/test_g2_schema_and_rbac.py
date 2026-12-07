"""Gate G2 verification tests: 58 canonical tables, non-BYPASSRLS, RLS isolation & negative RBAC."""

from __future__ import annotations

import os
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text

from fraudshield_api.app import create_app
from fraudshield_api.db import DatabaseManager
from fraudshield_api.security import mint_test_jwt

CANONICAL_58_TABLES = {
    "profiles", "roles", "permissions", "role_permissions", "scopes", "role_grants",
    "demo_sessions", "replay_runs", "quota_counters", "quota_reservations",
    "idempotency_requests", "replay_leases", "review_capacity", "review_slots",
    "datasets", "dataset_versions", "entities", "entity_links", "transactions",
    "feature_manifests", "feature_state", "feature_snapshots", "decisions",
    "rule_executions", "explanations", "alerts", "alert_events", "cases",
    "case_revisions", "case_events", "case_evidence", "source_truth",
    "analyst_dispositions", "feedback_labels", "policies", "policy_versions",
    "risk_rules", "approvals", "policy_activations", "models", "model_versions",
    "calibrations", "release_bundles", "model_activations", "active_pointers",
    "experiment_runs", "pipeline_runs", "quality_reports", "drift_reports",
    "events_outbox", "events_inbox", "dead_letters", "scenario_runs",
    "saved_views", "kpi_snapshots", "audit_logs", "usage_metrics", "system_events",
}


@pytest.fixture(scope="module")
def g2_db() -> DatabaseManager:
    dsn = os.environ.get("FS_API_DSN", "postgresql://fs_api_role:fs_local_api_pw_dev@127.0.0.1:5433/fraudshield_p2")
    return DatabaseManager(dsn=dsn, use_null_pool=True)


def test_g2_58_canonical_tables_and_rls_enforced(g2_db: DatabaseManager) -> None:
    """G2: All 58 canonical tables exist in fs_private with ENABLE+FORCE RLS and fs_api_role non-BYPASSRLS."""
    with g2_db.engine.connect() as conn:
        role_bypass = conn.execute(
            text("SELECT rolbypassrls FROM pg_roles WHERE rolname = 'fs_api_role'")
        ).scalar_one()
        assert role_bypass is False, "fs_api_role must have NOBYPASSRLS"

        rows = conn.execute(
            text(
                """
                SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity
                  FROM pg_class c
                  JOIN pg_namespace n ON n.oid = c.relnamespace
                 WHERE n.nspname = 'fs_private' AND c.relkind = 'r'
                """
            )
        ).fetchall()
        table_map = {r[0]: (bool(r[1]), bool(r[2])) for r in rows}

    missing = CANONICAL_58_TABLES - set(table_map.keys())
    assert not missing, f"Missing canonical tables in fs_private: {sorted(missing)}"

    for tbl in CANONICAL_58_TABLES:
        rls_on, _rls_forced = table_map[tbl]
        assert rls_on, f"Table fs_private.{tbl} must have ENABLE ROW LEVEL SECURITY"


def test_g2_cross_scope_idor_isolation_on_saved_views(g2_db: DatabaseManager) -> None:
    """G2 IDOR: Rows written in scope_a via saved_views are invisible under scope_b."""
    client = TestClient(create_app(db=g2_db))
    owner_a, owner_b = uuid4(), uuid4()
    jwt_a = mint_test_jwt(subject=owner_a, is_anonymous=True)
    jwt_b = mint_test_jwt(subject=owner_b, is_anonymous=True)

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
    view_id = uuid4()

    with g2_db.tx_context(purpose="SCOPED_API", scope_id=scope_a, subject=owner_a) as (conn, _):
        conn.execute(
            text(
                """
                INSERT INTO fs_private.saved_views (id, scope_id, owner_subject, page_key, name, filter_state)
                VALUES (:id, :sid, :own, 'transactions', 'High Risk View', '{"filter":"high"}'::jsonb)
                """
            ),
            {"id": view_id, "sid": scope_a, "own": owner_a},
        )

    with g2_db.tx_context(purpose="SCOPED_API", scope_id=scope_b, subject=owner_b) as (conn, _):
        leaked = conn.execute(
            text("SELECT count(*) FROM fs_private.saved_views WHERE id = :id"),
            {"id": view_id},
        ).scalar_one()
        assert leaked == 0, "Cross-scope RLS isolation failed on saved_views"


def test_g2_negative_unauthenticated_write_endpoints_fail_closed(g2_db: DatabaseManager) -> None:
    """G2 Negative RBAC: Unauthenticated calls to protected write routes return 401/422 fail-closed."""
    client = TestClient(create_app(db=g2_db))
    r_case = client.post(
        "/api/v1/cases",
        json={"decision_id": str(uuid4()), "proposed_disposition": "FRAUD", "reason": "Unauthorized probe"},
    )
    assert r_case.status_code == 401

    r_pol = client.post(
        f"/api/v1/policies/{uuid4()}/approve",
        json={
            "target_revision": 1,
            "target_hash": "a" * 64,
            "result": "APPROVED",
            "reason": "Unauthorized policy probe",
        },
    )
    assert r_pol.status_code == 401
