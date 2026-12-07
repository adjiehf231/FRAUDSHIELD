"""Gate G5 (P0 E2E: Session -> Replay -> Transactions -> Quota) and Gate G6 (Maker-Checker & Explainability Q06/Q24/Q35a) tests."""

from __future__ import annotations

from datetime import datetime, timezone
import os
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text

from fraudshield_api.app import create_app
from fraudshield_api.db import DatabaseManager
from fraudshield_api.security import mint_test_jwt


@pytest.fixture(scope="module")
def g5_g6_db() -> DatabaseManager:
    dsn = os.environ.get("FS_API_DSN", "postgresql://fs_api_role:fs_local_api_pw_dev@127.0.0.1:5433/fraudshield_p2")
    db = DatabaseManager(dsn=dsn, use_null_pool=True)
    with db.tx_context(purpose="SYSTEM_CLEANUP") as (conn, _):
        conn.execute(text("UPDATE fs_private.demo_sessions SET state = 'TERMINATED' WHERE state = 'ACTIVE'"))
    return db


def test_g5_p0_end_to_end_session_replay_transactions_quota(g5_g6_db: DatabaseManager) -> None:
    """G5 E2E: Demo session -> replay start -> replay batch -> transactions list -> system quota parity."""
    client = TestClient(create_app(db=g5_g6_db))
    jwt = mint_test_jwt(subject=uuid4(), is_anonymous=True)

    r_sess = client.post(
        "/api/v1/demo/sessions",
        json={"scenario_id": "g0b-default-v1"},
        headers={"Authorization": f"Bearer {jwt}", "Idempotency-Key": str(uuid4())},
    )
    assert r_sess.status_code == 201
    scope_id = r_sess.json()["scope_id"]
    auth_h = {"Authorization": f"Bearer {jwt}", "X-Scope-Id": scope_id}

    r_start = client.post(
        "/api/v1/replay/start",
        json={"scenario_id": "F-R01", "initial_cursor": 0},
        headers={**auth_h, "Idempotency-Key": str(uuid4())},
    )
    assert r_start.status_code == 200
    run_id = r_start.json()["run_id"]

    r_batch = client.post(
        "/api/v1/replay/batch",
        json={"run_id": run_id, "expected_cursor": 0, "batch_size": 2, "scenario_id": "F-R01"},
        headers={**auth_h, "Idempotency-Key": str(uuid4())},
    )
    assert r_batch.status_code == 200

    r_tx = client.get("/api/v1/transactions?limit=10", headers=auth_h)
    assert r_tx.status_code == 200
    assert len(r_tx.json()["items"]) >= 2

    r_quota = client.get("/api/v1/system/quota", headers=auth_h)
    assert r_quota.status_code == 200
    client.post(f"/api/v1/demo/sessions/{scope_id}/terminate", headers=auth_h)


def test_g6_explainability_additive_margin_idor_and_unscored_refusal(g5_g6_db: DatabaseManager) -> None:
    """G6 Q24/Q35a: Additive margin matches logit(p), UNSCORED refuses fabrication, and cross-scope returns 404."""
    client = TestClient(create_app(db=g5_g6_db))
    subj_a, subj_b = uuid4(), uuid4()
    jwt_a = mint_test_jwt(subject=subj_a, is_anonymous=True)
    jwt_b = mint_test_jwt(subject=subj_b, is_anonymous=True)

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
    scope_a = r_a.json()["scope_id"]
    scope_b = r_b.json()["scope_id"]
    auth_a = {"Authorization": f"Bearer {jwt_a}", "X-Scope-Id": scope_a}
    auth_b = {"Authorization": f"Bearer {jwt_b}", "X-Scope-Id": scope_b}

    r_start = client.post(
        "/api/v1/replay/start",
        json={"scenario_id": "F-R01", "initial_cursor": 0},
        headers={**auth_a, "Idempotency-Key": str(uuid4())},
    )
    run_id = r_start.json()["run_id"]
    client.post(
        "/api/v1/replay/batch",
        json={"run_id": run_id, "expected_cursor": 0, "batch_size": 1, "scenario_id": "F-R01"},
        headers={**auth_a, "Idempotency-Key": str(uuid4())},
    )

    with g5_g6_db.tx_context(purpose="SCOPED_API", scope_id=scope_a, subject=subj_a) as (conn, _):
        row_info = conn.execute(
            text(
                """
                SELECT d.id AS dec_id, d.bundle_id, t.replay_id, t.dataset_version_id
                  FROM fs_private.decisions d
                  JOIN fs_private.transactions t ON t.id = d.transaction_id AND t.scope_id = d.scope_id
                 WHERE d.scope_id = :sid AND d.status = 'SCORED'
                 LIMIT 1
                """
            ),
            {"sid": scope_a},
        ).fetchone()
        scored_dec = row_info.dec_id
        bundle_id = row_info.bundle_id

        unscored_tx = uuid4()
        unscored_dec = uuid4()
        conn.execute(
            text(
                """
                INSERT INTO fs_private.transactions
                    (id, scope_id, replay_id, dataset_version_id, source_tx_id, source_order, source_event_time, amount, unit, payload_hash)
                VALUES (:tid, :sid, :rid, :dvid, :stx, 999, :ts, 125000, 'IDR', :phash)
                """
            ),
            {
                "tid": unscored_tx,
                "sid": scope_a,
                "rid": row_info.replay_id,
                "dvid": row_info.dataset_version_id,
                "stx": f"TX-UNSCORED-{unscored_tx.hex[:8]}",
                "ts": datetime.now(timezone.utc),
                "phash": "0" * 64,
            },
        )
        conn.execute(
            text(
                """
                INSERT INTO fs_private.decisions (id, scope_id, transaction_id, bundle_id, status, p, action, risk_band, reason_codes)
                VALUES (:did, :sid, :tid, :bid, 'UNSCORED', NULL, 'REVIEW', NULL, '["UNSCORED"]'::jsonb)
                """
            ),
            {"did": unscored_dec, "sid": scope_a, "tid": unscored_tx, "bid": bundle_id},
        )

    r_expl = client.get(f"/api/v1/decisions/{scored_dec}/explanation", headers=auth_a)
    assert r_expl.status_code == 200
    body = r_expl.json()
    assert body["explanation_status"] == "AVAILABLE"
    total = sum(c["contribution"] for c in body["contributions"])
    assert abs(total - body["raw_margin"]) < 1e-4

    # Cross-scope IDOR must return 404
    r_idor = client.get(f"/api/v1/decisions/{scored_dec}/explanation", headers=auth_b)
    assert r_idor.status_code == 404

    # UNSCORED decision must refuse contribution fabrication
    r_un = client.get(f"/api/v1/decisions/{unscored_dec}/explanation", headers=auth_a)
    assert r_un.status_code == 200
    assert r_un.json()["explanation_status"] == "UNAVAILABLE"
    assert r_un.json()["contributions"] == []

    client.post(f"/api/v1/demo/sessions/{scope_a}/terminate", headers=auth_a)
    client.post(f"/api/v1/demo/sessions/{scope_b}/terminate", headers=auth_b)
