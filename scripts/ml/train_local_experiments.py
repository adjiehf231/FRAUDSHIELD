"""Local chronological ML training runner (DS-A -> Q13 split -> Dummy / Logistic / XGBoost -> fs_private.experiment_runs)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import uuid

import numpy as np
import sqlalchemy as sa
import xgboost as xgb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages" / "features"))
sys.path.insert(0, str(ROOT / "packages" / "domain"))

from fraudshield_domain.calibration import (  # noqa: E402
    compute_average_precision,
    compute_brier_score,
    evaluate_g4_holdout,
    sigmoid_calibrate,
)
from fraudshield_features.adapters import adapt_dataset_rows  # noqa: E402


def build_synthetic_dsa_stream(n_rows: int = 1200) -> list[dict[str, object]]:
    """Generate deterministic DS-A raw rows with realistic velocity & amount fraud signal."""
    rng = np.random.default_rng(42)
    base_ts = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rows: list[dict[str, object]] = []
    cust_recent: dict[str, list[datetime]] = {}

    for idx in range(1, n_rows + 1):
        cust = f"CUST-{idx % 120:03d}"
        ts = base_ts + timedelta(minutes=idx * 15)
        recent = [t for t in cust_recent.get(cust, []) if (ts - t) <= timedelta(hours=24)]
        prior_24h = len(recent)
        amount = float(np.round(np.exp(rng.normal(13.0, 1.15)), 2))
        logit = -3.4 + (1.45 if amount > 3_500_000 else 0.0) + (0.85 * min(prior_24h, 4)) + rng.normal(0.0, 0.45)
        prob = 1.0 / (1.0 + math.exp(-logit))
        is_fraud = 1 if rng.random() < prob else 0
        recent.append(ts)
        cust_recent[cust] = recent

        rows.append(
            {
                "TransactionID": idx,
                "TransactionDT": idx * 900,
                "TransactionAmt": amount,
                "card1": cust,
                "isFraud": is_fraud,
                "event_ts": ts.isoformat(),
            }
        )
    return rows


def extract_chronological_features(rows: list[Any]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build strictly causal features (amount, log_amount, prior_count_24h, review_slots) without future leakage."""
    cust_hist: dict[str, list[datetime]] = {}
    feats: list[list[float]] = []
    labels: list[int] = []
    amounts: list[float] = []

    for idx, r in enumerate(rows):
        recent = [t for t in cust_hist.get(r.customer_id, []) if (r.event_ts - t) <= timedelta(hours=24)]
        prior_24h = float(len(recent))
        recent.append(r.event_ts)
        cust_hist[r.customer_id] = recent

        review_slots = float((idx % 5) + 1)
        feats.append([r.amount, math.log1p(max(0.0, r.amount)), prior_24h, review_slots])
        labels.append(int(r.is_fraud))
        amounts.append(float(r.amount))

    return np.asarray(feats, dtype=np.float64), np.asarray(labels, dtype=np.int32), np.asarray(amounts, dtype=np.float64)


def build_calibration_bins(probs: list[float], labels: list[int], n_bins: int = 5) -> list[dict[str, float]]:
    bins: list[dict[str, float]] = []
    for b in range(n_bins):
        lo = b / n_bins
        hi = (b + 1) / n_bins
        paired = [(p, y) for p, y in zip(probs, labels) if (lo <= p < hi) or (b == n_bins - 1 and p == 1.0)]
        if not paired:
            bins.append({"bin_mid": round((lo + hi) / 2, 2), "pred": round((lo + hi) / 2, 3), "obs": 0.0, "count": 0})
        else:
            bins.append(
                {
                    "bin_mid": round((lo + hi) / 2, 2),
                    "pred": round(sum(p for p, _ in paired) / len(paired), 4),
                    "obs": round(sum(y for _, y in paired) / len(paired), 4),
                    "count": len(paired),
                }
            )
    return bins


def fit_logistic_gd(X: np.ndarray, y: np.ndarray, steps: int = 400, lr: float = 0.08, l2: float = 1e-2) -> tuple[np.ndarray, float, np.ndarray, np.ndarray]:
    mean = X.mean(axis=0)
    std = np.where(X.std(axis=0) > 1e-8, X.std(axis=0), 1.0)
    Xn = (X - mean) / std
    w = np.zeros(Xn.shape[1], dtype=np.float64)
    b = 0.0
    n = float(len(y))
    for _ in range(steps):
        z = np.clip(Xn @ w + b, -30.0, 30.0)
        p = 1.0 / (1.0 + np.exp(-z))
        err = p - y
        w -= lr * ((Xn.T @ err) / n + l2 * w)
        b -= lr * float(err.mean())
    return w, b, mean, std


def main() -> None:
    raw = build_synthetic_dsa_stream(1200)
    adapted, qsum = adapt_dataset_rows("DS-A", raw)
    n = len(adapted)
    tr_end = int(n * 0.6)
    va_end = int(n * 0.8)

    # Strict Q13 chronological verification
    assert adapted[tr_end - 1].event_ts < adapted[tr_end].event_ts < adapted[va_end].event_ts

    X_all, y_all, amt_all = extract_chronological_features(adapted)
    X_tr, y_tr = X_all[:tr_end], y_all[:tr_end]
    X_va, y_va = X_all[tr_end:va_end], y_all[tr_end:va_end]
    X_te, y_te, amt_te = X_all[va_end:], y_all[va_end:], amt_all[va_end:]

    # 1. DummyBaseline
    base_rate = float(y_tr.mean())
    dummy_probs = [min(0.999, max(0.001, base_rate)) for _ in range(len(y_te))]

    # 2. LogisticBaseline
    w, b, mean, std = fit_logistic_gd(X_tr, y_tr)
    z_te = np.clip(((X_te - mean) / std) @ w + b, -30.0, 30.0)
    log_probs = [float(1.0 / (1.0 + math.exp(-float(zi)))) for zi in z_te]

    # 3. XGBoostChampion
    clf = xgb.XGBClassifier(
        n_estimators=40,
        max_depth=3,
        learning_rate=0.08,
        subsample=0.9,
        colsample_bytree=0.9,
        eval_metric="logloss",
        random_state=42,
    )
    clf.fit(X_tr, y_tr, eval_set=[(X_va, y_va)], verbose=False)
    raw_te = clf.predict_proba(X_te)[:, 1]
    xgb_probs = [float(sigmoid_calibrate(math.log(max(1e-6, p) / max(1e-6, 1.0 - p)), slope=0.95, intercept=0.0)) for p in raw_te]

    candidates = [
        ("DummyBaseline-v1", dummy_probs),
        ("LogisticBaseline-v1", log_probs),
        ("XGBoostChampion-v1", xgb_probs),
    ]

    dsn = os.environ.get("FS_TRAIN_DSN") or "postgresql://fs_migrator:fs_local_migrator_pw_dev@127.0.0.1:5433/fraudshield_p2"
    engine = sa.create_engine(dsn)

    with engine.begin() as conn:
        conn.execute(sa.text("DELETE FROM fs_private.experiment_runs WHERE scope_id IS NULL"))
        for name, probs in candidates:
            rep = evaluate_g4_holdout(
                probs=probs,
                labels=y_te.tolist(),
                amounts=amt_te.tolist(),
                baseline_ap=0.35,
            )
            metrics = {
                "dataset": "DS-A",
                "split": "chronological_60_20_20",
                "train_rows": len(y_tr),
                "holdout_rows": rep.sample_count,
                "positives": rep.positive_count,
                "pr_auc": round(rep.average_precision, 4),
                "brier_score": round(rep.brier_score, 4),
                "baseline_cost": round(rep.baseline_cost, 2),
                "candidate_cost": round(rep.candidate_cost, 2),
                "passed_g4": rep.passed_g4,
                "manifest_sha256": qsum.manifest_sha256[:16],
                "calibration_bins": build_calibration_bins(probs, y_te.tolist()),
            }
            payload_json = json.dumps(metrics, sort_keys=True)
            report_hash = hashlib.sha256(f"{name}:{payload_json}".encode()).hexdigest()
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
                    "name": name,
                    "status": "PASSED_G4" if rep.passed_g4 else "BASELINE",
                    "metrics": payload_json,
                    "rhash": report_hash,
                },
            )
            print(
                f"Trained {name}: PR-AUC={metrics['pr_auc']} Brier={metrics['brier_score']} "
                f"Cost={metrics['candidate_cost']}/{metrics['baseline_cost']} G4={rep.passed_g4}"
            )


if __name__ == "__main__":
    main()
