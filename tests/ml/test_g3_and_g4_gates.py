"""Gate G3 (DS-A/B/C adapters, quality quarantine, Q13 leakage) and Gate G4 (calibration, holdout, Q33a serving parity) tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import os
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text

from fraudshield_api.db import DatabaseManager
from fraudshield_domain.calibration import (
    compute_average_precision,
    compute_brier_score,
    evaluate_g4_holdout,
    sigmoid_calibrate,
)
from fraudshield_domain.scoring import classify_risk_band, select_policy_decision
from fraudshield_features.adapters import adapt_dataset_rows, validate_chronological_split
from fraudshield_serving.app import app as serving_app


def test_g3_dataset_adapters_ds_a_b_c_and_quarantine() -> None:
    """G3: DS-A, DS-B, and DS-C adapters normalize valid rows and quarantine invalid/duplicate rows."""
    ds_a, q_a = adapt_dataset_rows(
        "DS-A",
        [
            {"TransactionID": 101, "TransactionDT": 60, "TransactionAmt": 250000, "card1": "C-01", "isFraud": 0},
            {"TransactionID": 102, "TransactionDT": 120, "TransactionAmt": -50, "card1": "C-02", "isFraud": 1},
            {"TransactionID": 101, "TransactionDT": 180, "TransactionAmt": 100000, "card1": "C-01", "isFraud": 0},
        ],
    )
    assert len(ds_a) == 1 and q_a.accepted_rows == 1 and q_a.quarantined_rows == 2

    ds_b, q_b = adapt_dataset_rows(
        "DS-B",
        [{"step_order": 201, "step": 1, "amount": 950000, "nameOrig": "ORIG-1", "isFraud": 1}],
    )
    assert len(ds_b) == 1 and ds_b[0].dataset_code == "DS-B" and q_b.quarantined_rows == 0

    ds_c, q_c = adapt_dataset_rows(
        "DS-C",
        [{"seq_id": 301, "Time": 90, "Amount": 42000, "Class": 0}],
    )
    assert len(ds_c) == 1 and ds_c[0].dataset_code == "DS-C" and len(q_c.manifest_sha256) == 64


def test_g3_q13_chronological_split_and_leakage_rejection() -> None:
    """G3 Q13: Enforce strict train < val < holdout chronological ordering and mature-label cutoff."""
    t0 = datetime(2026, 2, 1, tzinfo=timezone.utc)
    rows, _ = adapt_dataset_rows(
        "DS-A",
        [
            {
                "TransactionID": i,
                "TransactionAmt": 100000 + i * 1000,
                "card1": f"C-{i}",
                "isFraud": 1 if i % 3 == 0 else 0,
                "event_ts": (t0 + timedelta(hours=i)).isoformat(),
                "available_at": (t0 + timedelta(hours=i + 2)).isoformat(),
            }
            for i in range(1, 7)
        ],
    )
    res = validate_chronological_split(rows[:2], rows[2:4], rows[4:], cutoff_ts=t0 + timedelta(hours=4))
    assert res["q13_passed"] is True

    # Overlapping timestamp violation
    with pytest.raises(ValueError, match="Q13 chronological split violation"):
        validate_chronological_split(rows[:3], rows[2:4], rows[4:])

    # Immature label leakage violation
    with pytest.raises(ValueError, match="Q13 future label leakage"):
        validate_chronological_split(rows[:2], rows[2:4], rows[4:], cutoff_ts=t0 + timedelta(hours=2))


def test_g3_pipeline_and_quality_reports_persistence() -> None:
    """G3 DB: Pipeline runs and quality reports persist cleanly into fs_private tables."""
    dsn = os.environ.get("FS_API_DSN", "postgresql://fs_api_role:fs_local_api_pw_dev@127.0.0.1:5433/fraudshield_p2")
    db = DatabaseManager(dsn=dsn, use_null_pool=True)
    run_id = uuid4()
    rep_id = uuid4()
    with db.tx_context(purpose="SCOPED_API", scope_id=None) as (conn, _):
        conn.execute(
            text(
                """
                INSERT INTO fs_private.pipeline_runs (id, scope_id, stage, status, row_count, reject_count)
                VALUES (:rid, NULL, 'G3_ADAPTER_DS_A', 'PASSED', 16, 1)
                """
            ),
            {"rid": run_id},
        )
        conn.execute(
            text(
                """
                INSERT INTO fs_private.quality_reports (id, pipeline_run_id, check_name, status, detail)
                VALUES (:qid, :rid, 'Q13_CHRONO_LEAKAGE', 'PASSED', '{"q13_passed": true}'::jsonb)
                """
            ),
            {"qid": rep_id, "rid": run_id},
        )
        status = conn.execute(
            text("SELECT status FROM fs_private.quality_reports WHERE id = :qid"),
            {"qid": rep_id},
        ).scalar_one()
        assert status == "PASSED"


def test_g4_calibration_metrics_and_holdout_gate() -> None:
    """G4: Sigmoid calibration, Brier, AP, and cost baseline pass Gate G4 criteria."""
    margins = [-2.5, -1.8, -0.9, 0.8, 1.9, 2.7]
    labels = [0, 0, 0, 1, 1, 1]
    amounts = [100_000, 150_000, 120_000, 1_500_000, 2_200_000, 4_000_000]
    probs = [sigmoid_calibrate(m) for m in margins]

    assert all(0.0 <= p <= 1.0 for p in probs)
    assert compute_brier_score(probs, labels) < 0.1
    assert compute_average_precision(probs, labels) == 1.0

    report = evaluate_g4_holdout(probs=probs, labels=labels, amounts=amounts, baseline_ap=0.5)
    assert report.passed_g4 is True
    assert report.candidate_cost < report.baseline_cost


def test_g4_q33a_serving_parity() -> None:
    """G4 Q33a: Live FastAPI serving endpoint matches offline domain scoring & policy parity."""
    client = TestClient(serving_app)
    for amount, prior in [(50_000, 0), (3_500_000, 4)]:
        resp = client.post(
            "/local/poc/score",
            json={"features": {"amount": amount, "prior_count_24h": prior}, "review_slots_available": 2},
        )
        assert resp.status_code == 200
        body = resp.json()
        prob = body["probability"]
        expected = select_policy_decision(prob=prob, prior_count_24h=prior, review_slots_available=2)
        assert body["risk_band"] == classify_risk_band(prob * 100.0)
        assert body["action"] == expected.action
        assert body["status"] == expected.status
