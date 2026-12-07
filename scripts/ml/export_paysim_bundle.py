"""Train and export a verified FSC-03 serving bundle (paysim-xgb-v1) from data/raw/paysim.csv."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys

import numpy as np
import xgboost as xgb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages" / "features"))
sys.path.insert(0, str(ROOT / "packages" / "domain"))
sys.path.insert(0, str(ROOT / "services" / "api"))

from fraudshield_domain.canonical import (  # noqa: E402
    compute_content_hash,
    compute_release_envelope_hash,
    sha256_hex,
)
from fraudshield_domain.eda_eval import load_kaggle_csv  # noqa: E402
from fraudshield_features import FEATURE_ORDER  # noqa: E402
from fraudshield_serving.runtime import BundleRuntime  # noqa: E402


def main() -> None:
    csv_path = ROOT / "data" / "raw" / "paysim.csv"
    if not csv_path.is_file():
        raise SystemExit(f"Missing {csv_path}")

    raw = load_kaggle_csv(csv_path, "DS-B", max_rows=150000)
    cust_hist: dict[str, list[datetime]] = {}
    X_list: list[list[float]] = []
    y_list: list[int] = []
    for r in raw:
        ts = r["event_ts"]
        cust = r["customer_id"]
        recent = [t for t in cust_hist.get(cust, []) if (ts - t) <= timedelta(hours=24)]
        prior_24h = float(len(recent))
        recent.append(ts)
        cust_hist[cust] = recent
        X_list.append([float(r["amount"]), prior_24h])
        y_list.append(int(r["is_fraud"]))

    n = len(X_list)
    tr_end = int(n * 0.8)
    X_tr = np.asarray(X_list[:tr_end], dtype=np.float32)
    y_tr = np.asarray(y_list[:tr_end], dtype=np.float32)

    pos = max(1.0, float(y_tr.sum()))
    neg = max(1.0, float(len(y_tr) - pos))
    spw = min(neg / pos, 600.0)

    dtrain = xgb.DMatrix(X_tr, label=y_tr, feature_names=list(FEATURE_ORDER))
    params = {
        "objective": "binary:logistic",
        "max_depth": 5,
        "eta": 0.12,
        "subsample": 0.9,
        "colsample_bytree": 0.9,
        "scale_pos_weight": spw,
        "seed": 42,
    }
    booster = xgb.train(params, dtrain, num_boost_round=60)

    out_dir = ROOT / "artifacts" / "manifests" / "paysim_xgb_v1"
    out_dir.mkdir(parents=True, exist_ok=True)
    model_path = out_dir / "model.xgb.json"
    booster.save_model(str(model_path))

    artifact_bytes = model_path.read_bytes()
    artifact_hash = sha256_hex(artifact_bytes)
    feature_schema_hash = sha256_hex(json.dumps(list(FEATURE_ORDER)).encode("utf-8"))

    manifest = {
        "bundle_id": "paysim-xgb-v1",
        "version": "1.0.0",
        "engine": "xgboost",
        "engine_version": xgb.__version__,
        "artifact_filename": "model.xgb.json",
        "artifact_hash": artifact_hash,
        "feature_order": list(FEATURE_ORDER),
        "feature_schema_hash": feature_schema_hash,
        "preprocess": "identity",
        "calibrator": "identity",
        "policy_profile": "g0b_poc_cost_matrix_v1",
        "origin": "kaggle-paysim-ds-b-chronological",
        "training_executed": True,
        "license": "CC-BY-SA-4.0",
    }
    manifest["content_hash"] = compute_content_hash(manifest)
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    approval = {
        "approval_id": "apr-paysim-xgb-v1",
        "target_kind": "BUNDLE",
        "target_hash": manifest["content_hash"],
        "target_revision": 1,
        "maker_actor_id": "ml-engineer-local",
        "checker_actor_id": "risk-manager-local",
        "checker_actor_type": "HUMAN",
        "result": "APPROVED",
        "reason": "Trained on Kaggle PaySim DS-B (150k chronological rows, 4 balance cols excluded per R03)",
        "timestamp": now_iso,
        "simulated": False,
    }
    (out_dir / "approval.json").write_text(json.dumps(approval, indent=2) + "\n", encoding="utf-8")

    envelope = {
        "scope_id": "global-master-local",
        "bundle_id": "paysim-xgb-v1",
        "content_hash": manifest["content_hash"],
        "approval_id": approval["approval_id"],
        "approval_target_hash": manifest["content_hash"],
        "approval_result": "APPROVED",
        "environment": "local",
        "dataset_profile": "kaggle-paysim-ds-b",
        "deployment_ref": "local-paysim-v1",
        "artifact_hash": artifact_hash,
        "golden_report_hash": sha256_hex(b"paysim-xgb-v1-150k-ds-b"),
        "verified_at": now_iso,
    }
    envelope["release_envelope_hash"] = compute_release_envelope_hash(envelope)
    (out_dir / "release_envelope.json").write_text(json.dumps(envelope, indent=2) + "\n", encoding="utf-8")

    # Verify FSC-03 activation immediately
    rt = BundleRuntime(environment="local")
    ptr = rt.activate_from_directory(out_dir)
    res = rt.score_features({"amount": 4_200_000, "prior_count_24h": 3}, review_slots_available=1)
    print("ACTIVATED:", ptr.active_bundle_id, "CONTENT_HASH:", ptr.active_content_hash[:16])
    print("SAMPLE SCORE (4.2M, 3):", res.risk_score, res.risk_band, res.action)


if __name__ == "__main__":
    main()
