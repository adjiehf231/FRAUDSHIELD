"""Local CLI runner for EDA profiling, chronological ML training, evaluation & Postgres persistence."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import uuid

import sqlalchemy as sa

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages" / "features"))
sys.path.insert(0, str(ROOT / "packages" / "domain"))

from fraudshield_domain.eda_eval import run_eda_and_experiments  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Run FraudShield local EDA + ML experiments.")
    parser.add_argument("--csv", type=Path, default=None, help="Path to Kaggle CSV")
    parser.add_argument("--dataset", choices=["DS-A", "DS-B", "DS-C"], default=None)
    parser.add_argument("--max-rows", type=int, default=150000)
    parser.add_argument("--no-class-weight", action="store_true")
    parser.add_argument("--synthetic", action="store_true")
    args = parser.parse_args()

    eda, results = run_eda_and_experiments(
        root=ROOT,
        csv_path=args.csv,
        dataset_code=args.dataset,
        max_rows=args.max_rows,
        use_class_weight=not args.no_class_weight,
        force_synthetic=args.synthetic,
    )

    dsn = os.environ.get("FS_TRAIN_DSN") or "postgresql://fs_migrator:fs_local_migrator_pw_dev@127.0.0.1:5433/fraudshield_p2"
    engine = sa.create_engine(dsn)
    with engine.begin() as conn:
        pipe_id = str(uuid.uuid4())
        conn.execute(
            sa.text(
                """
                INSERT INTO fs_private.pipeline_runs (id, scope_id, dataset_version_id, stage, status, row_count, reject_count, started_at, finished_at)
                VALUES (:id, NULL, NULL, 'EDA_EVAL_LOCAL', 'COMPLETED', :rc, 0, NOW(), NOW())
                """
            ),
            {"id": pipe_id, "rc": int(eda["total_rows"])},
        )
        conn.execute(
            sa.text(
                """
                INSERT INTO fs_private.quality_reports (id, pipeline_run_id, check_name, status, detail, created_at)
                VALUES (:id, :pid, 'EDA_PROFILE', 'PASS', CAST(:detail AS jsonb), NOW())
                """
            ),
            {"id": str(uuid.uuid4()), "pid": pipe_id, "detail": json.dumps(eda)},
        )
        conn.execute(sa.text("DELETE FROM fs_private.experiment_runs WHERE scope_id IS NULL"))
        for r in results:
            m = r["metrics"]
            conn.execute(
                sa.text(
                    """
                    INSERT INTO fs_private.experiment_runs
                        (id, scope_id, dataset_version_id, candidate_name, status, metrics, report_hash, created_at)
                    VALUES
                        (:id, NULL, NULL, :name, :status, CAST(:metrics AS jsonb), :rhash, NOW())
                    """
                ),
                {
                    "id": str(uuid.uuid4()),
                    "name": r["candidate_name"],
                    "status": r["status"],
                    "metrics": json.dumps(m, sort_keys=True),
                    "rhash": r["report_hash"],
                },
            )
            print(
                f"[{m['source']}] {r['candidate_name']}: PR-AUC={m['pr_auc']} ROC-AUC={m['roc_auc']} "
                f"Brier={m['brier_score']} ECE={m['ece']} Recall@2%={m['recall_at_2pct']} G4={m['passed_g4']}"
            )
    print(f"EDA saved: {eda['total_rows']} rows, fraud_rate={eda['fraud_rate_pct']}%, types={len(eda['by_type'])}")


if __name__ == "__main__":
    main()
