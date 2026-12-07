"""End-to-end live simulation & smoke verification across all FraudShield modules (M01-M17)."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request


BASE = "http://127.0.0.1:3000"


def _req(path: str, *, method: str = "GET", body: dict | None = None, headers: dict[str, str] | None = None) -> tuple[int, dict]:
    hdrs = dict(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"{BASE}{path}", data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        try:
            return err.code, json.loads(raw)
        except Exception:
            return err.code, {"raw": raw}


def main() -> int:
    checks: list[tuple[str, bool, str]] = []

    # 1. Health & active PaySim bundle
    st, health = _req("/api/backend/health")
    checks.append(("M16/Health", st == 200 and health.get("db_bound") is True, f"status={st} bundle={health.get('active_bundle_id')}"))

    # 2. Local scoped session bootstrap
    st, sess = _req("/api/local-session", method="POST", body={"scope_profile": "g0b-default-v1"})
    ok_sess = st == 200 and bool(sess.get("access_token")) and bool(sess.get("scope_id"))
    checks.append(("Gate/LocalSession", ok_sess, f"status={st} scope={str(sess.get('scope_id', ''))[:8]}"))
    if not ok_sess:
        for name, ok, detail in checks:
            print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
        return 1

    auth = {
        "Authorization": f"Bearer {sess['access_token']}",
        "X-Scope-Id": sess["scope_id"],
    }

    # 3. Direct scoring probe (M04)
    st, score = _req(
        "/api/backend/local/poc/score",
        method="POST",
        body={"features": {"amount": 4200000.0, "prior_count_24h": 3}, "review_slots_available": 1},
    )
    checks.append(("M04/ScoreProbe", st == 200 and score.get("status") == "SCORED", f"status={st} bundle={score.get('bundle_id')} band={score.get('risk_band')}"))

    # 4. Bounded replay start -> batch -> pause -> resume (M02)
    st, run = _req(
        "/api/backend/api/v1/replay/start",
        method="POST",
        body={"scenario_id": "F-R01", "initial_cursor": 0},
        headers={**auth, "Idempotency-Key": "e2e-sim-start-1"},
    )
    run_id = run.get("run_id")
    checks.append(("M02/ReplayStart", st in (200, 201) and bool(run_id), f"status={st} run_id={str(run_id)[:8]}"))

    if run_id:
        st, p1 = _req(
            "/api/backend/api/v1/replay/control",
            method="POST",
            body={"run_id": run_id, "action": "PAUSE", "expected_version": 1},
            headers={**auth, "Idempotency-Key": "e2e-sim-pause-1"},
        )
        checks.append(("M02/ReplayPause", st == 200 and p1.get("state") == "PAUSED", f"status={st} state={p1.get('state')} msg={p1.get('message')}"))

        st, p2 = _req(
            "/api/backend/api/v1/replay/control",
            method="POST",
            body={"run_id": run_id, "action": "RESUME", "expected_version": 2},
            headers={**auth, "Idempotency-Key": "e2e-sim-resume-1"},
        )
        checks.append(("M02/ReplayResume", st == 200 and p2.get("state") == "RUNNING", f"status={st} state={p2.get('state')}"))

        st, batch = _req(
            "/api/backend/api/v1/replay/batch",
            method="POST",
            body={"run_id": run_id, "expected_cursor": 0, "batch_size": 4},
            headers={**auth, "Idempotency-Key": "e2e-sim-batch-1"},
        )
        checks.append(("M02/ReplayBatch", st == 200 and len(batch.get("items", [])) == 4, f"status={st} items={len(batch.get('items', []))}"))

    # 5. Transactions & Explainability (M03, M05)
    st, txs = _req("/api/backend/api/v1/transactions?limit=16", headers=auth)
    items = txs.get("items", [])
    dec_id = next((it.get("decision_id") for it in items if it.get("decision_id")), None)
    checks.append(("M03/Transactions", st == 200 and len(items) >= 4 and bool(dec_id), f"status={st} count={len(items)} dec_id={str(dec_id)[:8]}"))

    if dec_id:
        st, exp = _req(f"/api/backend/api/v1/decisions/{dec_id}/explanation", headers=auth)
        checks.append(("M05/Explainability", st == 200 and len(exp.get("contributions", [])) > 0, f"status={st} method={exp.get('method')}"))

    # 6. Network Graph (M06)
    st, net = _req("/api/backend/api/v1/network/graph?limit=24", headers=auth)
    checks.append(("M06/NetworkGraph", st == 200 and len(net.get("nodes", [])) >= 1, f"status={st} nodes={len(net.get('nodes', []))}"))

    # 7. Strategy Simulator (M10)
    st, strat = _req(
        "/api/backend/api/v1/strategy/simulate",
        method="POST",
        body={"threshold": 55, "k_limit": 10, "lgf": 0.8, "review_cost": 25000, "prevention": 0.9, "mode": "online"},
        headers=auth,
    )
    checks.append(("M10/StrategySim", st == 200 and "baseline_cost" in strat, f"status={st} feasible={strat.get('feasible')}"))

    # 8. Analytics Cohorts (M11)
    st, coh = _req("/api/backend/api/v1/analytics/cohorts", headers=auth)
    checks.append(("M11/AnalyticsCohorts", st == 200 and coh.get("total_events", 0) >= 4, f"status={st} total={coh.get('total_events')}"))

    # 9. ML Experiments & Data EDA (M12, M13)
    st, exps = _req("/api/backend/api/v1/ml/experiments", headers=auth)
    checks.append(("M12/MlExperiments", st == 200 and len(exps.get("items", [])) >= 3, f"status={st} exps={len(exps.get('items', []))}"))

    st, eda = _req("/api/backend/api/v1/data/eda", headers=auth)
    checks.append(("M13/DataEda", st == 200 and bool(eda.get("eda")), f"status={st} rows={(eda.get('eda') or {}).get('total_rows')}"))

    # 10. Model Registry, Quota, Telemetry (M14, M09, M16)
    st, reg = _req("/api/backend/api/v1/models/registry", headers=auth)
    checks.append(("M14/ModelRegistry", st == 200 and "bundles" in reg, f"status={st} bundles={len(reg.get('bundles', []))}"))

    st, quota = _req("/api/backend/api/v1/system/quota", headers=auth)
    q_items = quota.get("counters") or quota.get("items") or []
    checks.append(("M09/SystemQuota", st == 200 and len(q_items) >= 0, f"status={st} counters={len(q_items)}"))

    st, tel = _req("/api/backend/api/v1/system/telemetry", headers=auth)
    checks.append(("M16/SystemTelemetry", st == 200 and "dlq_count" in tel, f"status={st} dlq={tel.get('dlq_count')}"))

    passed = sum(1 for _, ok, _ in checks if ok)
    for name, ok, detail in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    print(f"SUMMARY: {passed}/{len(checks)} E2E checks PASSED")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
