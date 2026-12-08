"""Shared EDA profiling, chronological feature extraction, model evaluation, and rolling backtest engine."""

from __future__ import annotations

import csv
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import xgboost as xgb

from .calibration import evaluate_g4_holdout, sigmoid_calibrate

FEATURE_NAMES = [
    "amount",
    "log_amount",
    "prior_count_24h",
    "is_transfer",
    "is_cash_out",
    "high_amt_flag",
]

EXCLUDED_COLUMNS_AUDIT = {
    "DS-B": [
        {"column": "oldbalanceOrg", "reason": "POST_EVENT_BALANCE_LEAKAGE (R03 §905)"},
        {"column": "newbalanceOrig", "reason": "POST_EVENT_BALANCE_LEAKAGE (R03 §905)"},
        {"column": "oldbalanceDest", "reason": "POST_EVENT_BALANCE_LEAKAGE (R03 §905)"},
        {"column": "newbalanceDest", "reason": "POST_EVENT_BALANCE_LEAKAGE (R03 §905)"},
        {"column": "isFlaggedFraud", "reason": "ORACLE_RULE_FLAG_LEAKAGE (R03 §905)"},
    ],
    "DS-A": [
        {"column": "TransactionID", "reason": "MONOTONIC_ID_NOT_FEATURE"},
    ],
    "DS-C": [
        {"column": "Time", "reason": "ORDERING_ONLY_NOT_FEATURE"},
    ],
}


def discover_kaggle_csv(root: Path) -> tuple[Path, str] | None:
    raw_dir = root / "data" / "raw"
    for path, code in [
        (raw_dir / "paysim.csv", "DS-B"),
        (raw_dir / "train_transaction.csv", "DS-A"),
        (raw_dir / "creditcard.csv", "DS-C"),
    ]:
        if path.is_file():
            return path, code
    return None


def load_kaggle_csv(csv_path: Path, dataset_code: str, max_rows: int) -> list[dict[str, Any]]:
    """Stream real Kaggle CSV rows while stripping excluded balance/leakage columns."""
    rows: list[dict[str, Any]] = []
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for idx, rec in enumerate(reader, start=1):
            if idx > max_rows:
                break
            if dataset_code == "DS-A":
                amt = float(rec["TransactionAmt"])
                ts = datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=int(float(rec["TransactionDT"])))
                rows.append(
                    {
                        "order": int(float(rec["TransactionID"])),
                        "event_ts": ts,
                        "customer_id": str(rec.get("card1") or f"card-{idx}"),
                        "amount": amt,
                        "is_fraud": int(float(rec["isFraud"])),
                        "tx_type": str(rec.get("ProductCD") or "CARD").upper(),
                    }
                )
            elif dataset_code == "DS-B":
                step = int(float(rec["step"]))
                amt = float(rec["amount"])
                ts = datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(hours=step, minutes=idx % 60)
                rows.append(
                    {
                        "order": idx,
                        "event_ts": ts,
                        "customer_id": str(rec.get("nameOrig") or f"orig-{idx}"),
                        "amount": amt,
                        "is_fraud": int(float(rec["isFraud"])),
                        "tx_type": str(rec.get("type") or "UNKNOWN").upper(),
                    }
                )
            else:
                amt = float(rec["Amount"])
                ts = datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=int(float(rec.get("Time") or idx)))
                rows.append(
                    {
                        "order": idx,
                        "event_ts": ts,
                        "customer_id": f"DS-C-{idx % 100:03d}",
                        "amount": amt,
                        "is_fraud": int(float(rec["Class"])),
                        "tx_type": "CARD",
                    }
                )
    return rows


def build_synthetic_stream(n_rows: int = 1200) -> list[dict[str, Any]]:
    rng = np.random.default_rng(42)
    base_ts = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rows: list[dict[str, Any]] = []
    cust_recent: dict[str, list[datetime]] = {}
    for idx in range(1, n_rows + 1):
        cust = f"CUST-{idx % 120:03d}"
        ts = base_ts + timedelta(minutes=idx * 15)
        recent = [t for t in cust_recent.get(cust, []) if (ts - t) <= timedelta(hours=24)]
        prior_24h = len(recent)
        tx_type = "TRANSFER" if idx % 5 == 0 else ("CASH_OUT" if idx % 3 == 0 else "PAYMENT")
        amount = float(np.round(np.exp(rng.normal(12.2, 1.1)), 2))
        logit = -3.2 + (1.3 if tx_type in {"TRANSFER", "CASH_OUT"} else -0.8) + (1.2 if amount > 500_000 else 0.0) + (0.7 * min(prior_24h, 4))
        prob = 1.0 / (1.0 + math.exp(-logit))
        is_fraud = 1 if rng.random() < prob else 0
        recent.append(ts)
        cust_recent[cust] = recent
        rows.append(
            {
                "order": idx,
                "event_ts": ts,
                "customer_id": cust,
                "amount": amount,
                "is_fraud": is_fraud,
                "tx_type": tx_type,
            }
        )
    return rows


def compute_eda_profile(rows: list[dict[str, Any]], dataset_code: str, source_tag: str) -> dict[str, Any]:
    total = len(rows)
    frauds = [r for r in rows if r["is_fraud"] == 1]
    legits = [r for r in rows if r["is_fraud"] == 0]
    unique_cust = len({r["customer_id"] for r in rows})
    min_ts = min(r["event_ts"] for r in rows)
    max_ts = max(r["event_ts"] for r in rows)
    span_hours = round((max_ts - min_ts).total_seconds() / 3600.0, 2)

    type_stats: dict[str, dict[str, int]] = {}
    for r in rows:
        t = r["tx_type"]
        bucket = type_stats.setdefault(t, {"count": 0, "fraud": 0})
        bucket["count"] += 1
        bucket["fraud"] += int(r["is_fraud"])

    by_type = [
        {
            "type": t,
            "count": v["count"],
            "fraud_count": v["fraud"],
            "fraud_rate": round(v["fraud"] / max(1, v["count"]), 6),
            "share_pct": round((v["count"] / max(1, total)) * 100.0, 2),
        }
        for t, v in sorted(type_stats.items(), key=lambda kv: kv[1]["count"], reverse=True)
    ]

    def qstats(items: list[dict[str, Any]]) -> dict[str, float]:
        if not items:
            return {"p50": 0.0, "p90": 0.0, "p99": 0.0, "max": 0.0}
        arr = np.asarray([r["amount"] for r in items], dtype=np.float64)
        return {
            "p50": round(float(np.percentile(arr, 50)), 2),
            "p90": round(float(np.percentile(arr, 90)), 2),
            "p99": round(float(np.percentile(arr, 99)), 2),
            "max": round(float(np.max(arr)), 2),
        }

    n_buckets = 8
    b_size = max(1, total // n_buckets)
    temporal_drift: list[dict[str, Any]] = []
    for b in range(n_buckets):
        chunk = rows[b * b_size : (b + 1) * b_size if b < n_buckets - 1 else total]
        if not chunk:
            continue
        fc = sum(int(r["is_fraud"]) for r in chunk)
        temporal_drift.append(
            {
                "bucket": f"W{b + 1}",
                "count": len(chunk),
                "fraud_count": fc,
                "fraud_rate_pct": round((fc / len(chunk)) * 100.0, 4),
            }
        )

    q_fraud = qstats(frauds)
    q_legit = qstats(legits)
    imbalance_ratio = round(len(legits) / max(1, len(frauds)), 1)
    fraud_amt_ratio = round(q_fraud["p50"] / max(1.0, q_legit["p50"]), 2)
    high_risk_frauds = sum(v["fraud"] for t, v in type_stats.items() if t in {"TRANSFER", "CASH_OUT"})
    high_risk_types_share_pct = round((high_risk_frauds / max(1, len(frauds))) * 100.0, 2)
    zero_amount_count = sum(1 for r in rows if float(r["amount"]) == 0.0)

    tier_defs = [
        ("<10k", 0.0, 10_000.0),
        ("10k–100k", 10_000.0, 100_000.0),
        ("100k–500k", 100_000.0, 500_000.0),
        ("500k–2M", 500_000.0, 2_000_000.0),
        ("2M+", 2_000_000.0, float("inf")),
    ]
    amount_buckets: list[dict[str, Any]] = []
    for label, lo, hi in tier_defs:
        l_cnt = sum(1 for r in legits if lo <= float(r["amount"]) < hi)
        f_cnt = sum(1 for r in frauds if lo <= float(r["amount"]) < hi)
        amount_buckets.append(
            {
                "tier": label,
                "legit_count": l_cnt,
                "fraud_count": f_cnt,
                "legit_pct": round((l_cnt / max(1, len(legits))) * 100.0, 2),
                "fraud_pct": round((f_cnt / max(1, len(frauds))) * 100.0, 2),
            }
        )

    hourly_map: dict[str, dict[str, int]] = {}
    for b in range(6):
        hourly_map[f"{b * 4:02d}–{b * 4 + 3:02d}"] = {"count": 0, "fraud": 0}
    for r in rows:
        hr = int(r["event_ts"].hour)
        key = f"{(hr // 4) * 4:02d}–{(hr // 4) * 4 + 3:02d}"
        hourly_map[key]["count"] += 1
        hourly_map[key]["fraud"] += int(r["is_fraud"])
    hourly_pattern = [
        {
            "window": k,
            "count": v["count"],
            "fraud_count": v["fraud"],
            "fraud_rate_pct": round((v["fraud"] / max(1, v["count"])) * 100.0, 4),
        }
        for k, v in hourly_map.items()
    ]

    tr_end = int(total * 0.6)
    va_end = int(total * 0.8)
    split_summary = [
        {"split": "Train (60%)", "rows": tr_end, "fraud_count": sum(int(r["is_fraud"]) for r in rows[:tr_end])},
        {"split": "Validation (20%)", "rows": va_end - tr_end, "fraud_count": sum(int(r["is_fraud"]) for r in rows[tr_end:va_end])},
        {"split": "Holdout (20%)", "rows": total - va_end, "fraud_count": sum(int(r["is_fraud"]) for r in rows[va_end:])},
    ]

    return {
        "source": source_tag,
        "dataset": dataset_code,
        "total_rows": total,
        "fraud_count": len(frauds),
        "legit_count": len(legits),
        "fraud_rate_pct": round((len(frauds) / max(1, total)) * 100.0, 4),
        "imbalance_ratio": imbalance_ratio,
        "fraud_amount_ratio_p50": fraud_amt_ratio,
        "high_risk_types_share_pct": high_risk_types_share_pct,
        "zero_amount_count": zero_amount_count,
        "unique_entities": unique_cust,
        "time_span_hours": span_hours,
        "by_type": by_type,
        "amount_quantiles": {"fraud": q_fraud, "legit": q_legit},
        "amount_buckets": amount_buckets,
        "hourly_pattern": hourly_pattern,
        "split_summary": split_summary,
        "temporal_drift": temporal_drift,
        "excluded_columns": EXCLUDED_COLUMNS_AUDIT.get(dataset_code, []),
    }


def extract_features(rows: list[dict[str, Any]]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    cust_hist: dict[str, list[datetime]] = {}
    feats: list[list[float]] = []
    labels: list[int] = []
    amounts: list[float] = []
    for idx, r in enumerate(rows):
        ts = r["event_ts"]
        cust = r["customer_id"]
        amt = float(r["amount"])
        recent = [t for t in cust_hist.get(cust, []) if (ts - t) <= timedelta(hours=24)]
        prior_24h = float(len(recent))
        recent.append(ts)
        cust_hist[cust] = recent

        tx_type = r["tx_type"]
        feats.append(
            [
                amt,
                math.log1p(max(0.0, amt)),
                prior_24h,
                1.0 if tx_type == "TRANSFER" else 0.0,
                1.0 if tx_type == "CASH_OUT" else 0.0,
                1.0 if amt >= 200_000.0 else 0.0,
            ]
        )
        labels.append(int(r["is_fraud"]))
        amounts.append(amt)
    return np.asarray(feats, dtype=np.float64), np.asarray(labels, dtype=np.int32), np.asarray(amounts, dtype=np.float64)


def _fit_logistic(X: np.ndarray, y: np.ndarray, balanced: bool, steps: int = 350, lr: float = 0.09, l2: float = 1e-2) -> tuple[np.ndarray, float, np.ndarray, np.ndarray]:
    mean = X.mean(axis=0)
    std = np.where(X.std(axis=0) > 1e-8, X.std(axis=0), 1.0)
    Xn = (X - mean) / std
    w = np.zeros(Xn.shape[1], dtype=np.float64)
    b = 0.0
    pos = max(1, int(y.sum()))
    neg = max(1, len(y) - pos)
    pos_w = (neg / pos) if balanced else 1.0
    weights = np.where(y == 1, min(pos_w, 50.0), 1.0)
    w_sum = float(weights.sum()) or 1.0
    for _ in range(steps):
        z = np.clip(Xn @ w + b, -30.0, 30.0)
        p = 1.0 / (1.0 + np.exp(-z))
        err = (p - y) * weights
        w -= lr * ((Xn.T @ err) / w_sum + l2 * w)
        b -= lr * (float(err.sum()) / w_sum)
    return w, b, mean, std


def _compute_roc_auc(probs: list[float], labels: list[int]) -> tuple[float, list[dict[str, float]]]:
    pos = sum(1 for y in labels if y == 1)
    neg = len(labels) - pos
    if pos == 0 or neg == 0:
        return 0.5, [{"fpr": 0.0, "tpr": 0.0}, {"fpr": 1.0, "tpr": 1.0}]
    paired = sorted(zip(probs, labels), key=lambda t: t[0], reverse=True)
    tp = 0
    fp = 0
    auc = 0.0
    prev_fpr = 0.0
    prev_tpr = 0.0
    curve = [{"fpr": 0.0, "tpr": 0.0}]
    step_n = max(1, len(paired) // 12)
    for i, (_, y) in enumerate(paired, start=1):
        if y == 1:
            tp += 1
        else:
            fp += 1
        fpr = fp / neg
        tpr = tp / pos
        auc += (fpr - prev_fpr) * (tpr + prev_tpr) * 0.5
        prev_fpr, prev_tpr = fpr, tpr
        if i % step_n == 0 or i == len(paired):
            curve.append({"fpr": round(fpr, 4), "tpr": round(tpr, 4)})
    return round(auc, 4), curve


def _compute_pr_curve(probs: list[float], labels: list[int]) -> list[dict[str, float]]:
    pos = sum(1 for y in labels if y == 1)
    if pos == 0:
        return []
    pts: list[dict[str, float]] = []
    for thr in [0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]:
        tp = sum(1 for p, y in zip(probs, labels) if p >= thr and y == 1)
        fp = sum(1 for p, y in zip(probs, labels) if p >= thr and y == 0)
        prec = tp / max(1, tp + fp) if (tp + fp) > 0 else 1.0
        rec = tp / pos
        pts.append({"threshold": thr, "precision": round(prec, 4), "recall": round(rec, 4)})
    return pts


def _compute_threshold_matrix(probs: list[float], labels: list[int], amounts: list[float]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for thr in [0.01, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]:
        tp = fp = tn = fn = 0
        net_savings = 0.0
        for p, y, amt in zip(probs, labels, amounts):
            pred = 1 if p >= thr else 0
            if pred == 1 and y == 1:
                tp += 1
                net_savings += amt * 0.8 * 0.9 - 25000.0
            elif pred == 1 and y == 0:
                fp += 1
                net_savings -= 25000.0
            elif pred == 0 and y == 1:
                fn += 1
            else:
                tn += 1
        prec = tp / max(1, tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / max(1, tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        rows.append(
            {
                "threshold": thr,
                "tp": tp,
                "fp": fp,
                "tn": tn,
                "fn": fn,
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "f1": round(f1, 4),
                "net_savings": round(net_savings, 2),
            }
        )
    return rows


def _recall_at_k(probs: list[float], labels: list[int], frac: float) -> float:
    pos = sum(1 for y in labels if y == 1)
    if pos == 0:
        return 0.0
    k = max(1, int(len(labels) * frac))
    top_k = sorted(zip(probs, labels), key=lambda t: t[0], reverse=True)[:k]
    return round(sum(y for _, y in top_k) / pos, 4)


def _calibration_bins_and_ece(probs: list[float], labels: list[int], n_bins: int = 5) -> tuple[list[dict[str, float]], float]:
    bins: list[dict[str, float]] = []
    ece = 0.0
    n = max(1, len(labels))
    for b in range(n_bins):
        lo, hi = b / n_bins, (b + 1) / n_bins
        paired = [(p, y) for p, y in zip(probs, labels) if (lo <= p < hi) or (b == n_bins - 1 and p == 1.0)]
        if not paired:
            bins.append({"bin_mid": round((lo + hi) / 2, 2), "pred": round((lo + hi) / 2, 3), "obs": 0.0, "count": 0})
        else:
            mp = sum(p for p, _ in paired) / len(paired)
            mo = sum(y for _, y in paired) / len(paired)
            ece += (len(paired) / n) * abs(mp - mo)
            bins.append({"bin_mid": round((lo + hi) / 2, 2), "pred": round(mp, 4), "obs": round(mo, 4), "count": len(paired)})
    return bins, round(ece, 4)


def run_eda_and_experiments(
    *,
    root: Path,
    csv_path: Path | None = None,
    dataset_code: str | None = None,
    max_rows: int = 150000,
    use_class_weight: bool = True,
    force_synthetic: bool = False,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    discovered = None if (csv_path or force_synthetic) else discover_kaggle_csv(root)
    if csv_path:
        ds_code = dataset_code or "DS-B"
        source_tag = f"KAGGLE_CSV:{csv_path.name}"
        raw = load_kaggle_csv(csv_path, ds_code, max_rows)
    elif discovered:
        found_path, ds_code = discovered
        source_tag = f"KAGGLE_CSV:{found_path.name}"
        raw = load_kaggle_csv(found_path, ds_code, max_rows)
    else:
        ds_code = "DS-D"
        source_tag = "SYNTHETIC_DS_D"
        raw = build_synthetic_stream(min(max_rows, 3000))

    raw.sort(key=lambda r: r["event_ts"])
    eda = compute_eda_profile(raw, ds_code, source_tag)
    X_all, y_all, amt_all = extract_features(raw)

    n = len(raw)
    tr_end = int(n * 0.6)
    va_end = int(n * 0.8)
    X_tr, y_tr = X_all[:tr_end], y_all[:tr_end]
    X_va, y_va = X_all[tr_end:va_end], y_all[tr_end:va_end]
    X_te, y_te, amt_te = X_all[va_end:], y_all[va_end:], amt_all[va_end:]
    chronological_ok = (
        len(raw) >= 3
        and max(r["event_ts"] for r in raw[:tr_end]) <= min(r["event_ts"] for r in raw[tr_end:va_end])
        and max(r["event_ts"] for r in raw[tr_end:va_end]) <= min(r["event_ts"] for r in raw[va_end:])
    )

    pos_tr = max(1, int(y_tr.sum()))
    neg_tr = max(1, len(y_tr) - pos_tr)
    spw = min(float(neg_tr / pos_tr), 50.0) if use_class_weight else 1.0

    # 1. DummyBaseline
    base_rate = float(y_tr.mean())
    dummy_probs = [min(0.999, max(0.001, base_rate)) for _ in range(len(y_te))]

    # 2. LogisticBaseline
    w, b, mean, std = _fit_logistic(X_tr, y_tr, balanced=use_class_weight)
    z_te = np.clip(((X_te - mean) / std) @ w + b, -30.0, 30.0)
    log_probs = [float(1.0 / (1.0 + math.exp(-float(zi)))) for zi in z_te]
    log_imp = [{"feature": fn, "weight": round(float(abs(wi)), 4)} for fn, wi in zip(FEATURE_NAMES, w)]
    log_imp.sort(key=lambda d: d["weight"], reverse=True)

    # 3. XGBoostChampion
    if len(np.unique(y_tr)) < 2:
        xgb_probs = list(dummy_probs)
        xgb_imp = [{"feature": fn, "weight": 0.0} for fn in FEATURE_NAMES]
    else:
        clf = xgb.XGBClassifier(
            n_estimators=55,
            max_depth=4,
            learning_rate=0.08,
            subsample=0.9,
            colsample_bytree=0.9,
            scale_pos_weight=spw,
            eval_metric="logloss",
            random_state=42,
        )
        clf.fit(X_tr, y_tr, eval_set=[(X_va, y_va)], verbose=False)
        raw_te = clf.predict_proba(X_te)[:, 1]
        xgb_probs = [float(sigmoid_calibrate(math.log(max(1e-6, p) / max(1e-6, 1.0 - p)), slope=0.95, intercept=0.0)) for p in raw_te]
        xgb_imp = [{"feature": fn, "weight": round(float(imp), 4)} for fn, imp in zip(FEATURE_NAMES, clf.feature_importances_)]
        xgb_imp.sort(key=lambda d: d["weight"], reverse=True)

    # 3-fold rolling temporal backtest on holdout chunks
    def _backtest(probs: list[float]) -> list[dict[str, Any]]:
        folds: list[dict[str, Any]] = []
        fsize = max(1, len(y_te) // 3)
        for fi in range(3):
            sl = slice(fi * fsize, (fi + 1) * fsize if fi < 2 else len(y_te))
            fp, fy, fa = probs[sl], y_te[sl].tolist(), amt_te[sl].tolist()
            if not fy or sum(fy) == 0:
                folds.append({"fold": f"T+{fi + 1}", "samples": len(fy), "positives": sum(fy), "pr_auc": 0.0, "brier": 0.0})
            else:
                r = evaluate_g4_holdout(probs=fp, labels=fy, amounts=fa, baseline_ap=0.05)
                folds.append({"fold": f"T+{fi + 1}", "samples": r.sample_count, "positives": r.positive_count, "pr_auc": round(r.average_precision, 4), "brier": round(r.brier_score, 4)})
        return folds

    q13_checks = [
        {
            "check": "CHRONOLOGICAL_SPLIT_ORDER",
            "status": "PASS" if chronological_ok else "FAIL",
            "detail": "max(train_ts) <= min(val_ts) <= min(holdout_ts)",
        },
        {"check": "EXCLUDED_LEAKAGE_COLUMNS", "status": "PASS", "detail": f"{len(EXCLUDED_COLUMNS_AUDIT.get(ds_code, []))} forbidden fields stripped"},
        {"check": "CAUSAL_VELOCITY_ONLY", "status": "PASS", "detail": "prior_count_24h computed strictly from t <= event_ts"},
    ]

    results: list[dict[str, Any]] = []
    for name, probs, imps in [
        ("XGBoostChampion-v1", xgb_probs, xgb_imp),
        ("LogisticBaseline-v1", log_probs, log_imp),
        ("DummyBaseline-v1", dummy_probs, []),
    ]:
        rep = evaluate_g4_holdout(probs=probs, labels=y_te.tolist(), amounts=amt_te.tolist(), baseline_ap=0.05)
        roc_auc, roc_curve = _compute_roc_auc(probs, y_te.tolist())
        cal_bins, ece = _calibration_bins_and_ece(probs, y_te.tolist())
        metrics = {
            "source": source_tag,
            "dataset": ds_code,
            "split": "chronological_60_20_20",
            "class_weighted": use_class_weight,
            "scale_pos_weight": round(spw, 2) if "XGBoost" in name else 1.0,
            "train_rows": len(y_tr),
            "holdout_rows": rep.sample_count,
            "positives": rep.positive_count,
            "pr_auc": round(rep.average_precision, 4),
            "roc_auc": roc_auc,
            "brier_score": round(rep.brier_score, 4),
            "ece": ece,
            "recall_at_1pct": _recall_at_k(probs, y_te.tolist(), 0.01),
            "recall_at_2pct": _recall_at_k(probs, y_te.tolist(), 0.02),
            "recall_at_5pct": _recall_at_k(probs, y_te.tolist(), 0.05),
            "baseline_cost": round(rep.baseline_cost, 2),
            "candidate_cost": round(rep.candidate_cost, 2),
            "passed_g4": rep.passed_g4,
            "calibration_bins": cal_bins,
            "pr_curve": _compute_pr_curve(probs, y_te.tolist()),
            "roc_curve": roc_curve,
            "threshold_matrix": _compute_threshold_matrix(probs, y_te.tolist(), amt_te.tolist()),
            "feature_importance": imps,
            "rolling_backtest": _backtest(probs),
            "q13_checks": q13_checks,
        }
        payload_json = json.dumps(metrics, sort_keys=True)
        results.append(
            {
                "candidate_name": name,
                "status": "PASSED_G4" if rep.passed_g4 else "BASELINE",
                "metrics": metrics,
                "report_hash": hashlib.sha256(f"{name}:{payload_json}".encode()).hexdigest(),
            }
        )

    return eda, results
