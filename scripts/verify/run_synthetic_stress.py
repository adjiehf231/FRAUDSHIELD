"""Automated synthetic DS-D stress-test suite for model (paysim-xgb-v1) & end-to-end program."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:3000"


def _req(path: str, *, method: str = "GET", body: dict | None = None, headers: dict[str, str] | None = None) -> tuple[int, dict, float]:
    hdrs = dict(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"{BASE}{path}", data=data, headers=hdrs, method=method)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            ms = (time.perf_counter() - t0) * 1000.0
            return resp.status, json.loads(resp.read().decode("utf-8")), ms
    except urllib.error.HTTPError as err:
        ms = (time.perf_counter() - t0) * 1000.0
        raw = err.read().decode("utf-8", errors="replace")
        try:
            return err.code, json.loads(raw), ms
        except Exception:
            return err.code, {"raw": raw}, ms


def main() -> int:
    checks: list[tuple[str, bool, str]] = []

    # 1. Model Probe Stress Matrix (Normal, Burst, Boundary, Invalid/Quarantine)
    latencies: list[float] = []
    probes = [
        ("NormalRetail", {"amount": 65000.0, "prior_count_24h": 0}, 2, 200, "SCORED"),
        ("BurstHighAmt", {"amount": 18500000.0, "prior_count_24h": 5}, 1, 200, "SCORED"),
        ("ZeroAmountBoundary", {"amount": 0.0, "prior_count_24h": 0}, 1, 200, "SCORED"),
        ("ZeroSlotCapacity", {"amount": 5000000.0, "prior_count_24h": 2}, 0, 200, None),
        ("NegativeAmountQuarantine", {"amount": -100.0, "prior_count_24h": 0}, 1, 422, None),
    ]
    for label, feats, slots, exp_http, exp_status in probes:
        st, res, ms = _req(
            "/api/backend/local/poc/score",
            method="POST",
            body={"features": feats, "review_slots_available": slots},
        )
        latencies.append(ms)
        ok = st == exp_http and (exp_status is None or res.get("status") == exp_status)
        checks.append((f"ModelProbe/{label}", ok, f"http={st} status={res.get('status')} score={res.get('risk_score')} ({ms:.1f}ms)"))

    p95_ms = sorted(latencies)[max(0, int(len(latencies) * 0.95) - 1)]
    checks.append(("NFR/ProbeLatencyP95<300ms", p95_ms < 300.0, f"p95={p95_ms:.1f}ms"))

    # 2. Scoped Session + Full DS-D Synthetic Seeding
    st, sess, _ = _req("/api/local-session", method="POST", body={"scope_profile": "g0b-default-v1"})
    ok_sess = st == 200 and bool(sess.get("access_token"))
    checks.append(("Session/Bootstrap", ok_sess, f"http={st}"))
    if not ok_sess:
        for n, ok, d in checks:
            print(f"[{'PASS' if ok else 'FAIL'}] {n}: {d}")
        return 1

    auth = {"Authorization": f"Bearer {sess['access_token']}", "X-Scope-Id": sess["scope_id"]}

    st, seeded, ms = _req("/api/backend/api/v1/demo/seed-synthetic", method="POST", headers=auth)
    checks.append(
        (
            "DS-D/SeedSynthetic",
            st == 200 and seeded.get("events_processed", 0) >= 9 and seeded.get("edges_created", 0) >= 6 and len(seeded.get("cases", [])) >= 1,
            f"http={st} events={seeded.get('events_processed')} edges={seeded.get('edges_created')} cases={len(seeded.get('cases', []))} bundle={seeded.get('bundle_id')} ({ms:.1f}ms)",
        )
    )

    # 3. Verify Transactions (varied bands: LOW, MEDIUM, HIGH), Explainability, Network Graph, Strategy & Cohorts
    st, txs, _ = _req("/api/backend/api/v1/transactions?limit=16", headers=auth)
    items = txs.get("items", [])
    bands = {it.get("risk_band") for it in items if it.get("risk_band")}
    dec_id = next((it.get("decision_id") for it in items if it.get("decision_id")), None)
    checks.append(("Program/TransactionsVaried", st == 200 and len(items) >= 9 and {"LOW", "MEDIUM", "HIGH"}.issubset(bands), f"count={len(items)} bands={sorted(bands)}"))

    if dec_id:
        st, exp, _ = _req(f"/api/backend/api/v1/decisions/{dec_id}/explanation", headers=auth)
        checks.append(("Program/ExplainabilitySHAP", st == 200 and len(exp.get("contributions", [])) > 0, f"method={exp.get('method')}"))

    st, net, _ = _req("/api/backend/api/v1/network/graph?limit=24", headers=auth)
    checks.append(("Program/FraudRingGraph", st == 200 and len(net.get("nodes", [])) >= 6 and len(net.get("edges", [])) >= 6, f"nodes={len(net.get('nodes', []))} edges={len(net.get('edges', []))}"))

    st, strat, _ = _req(
        "/api/backend/api/v1/strategy/simulate",
        method="POST",
        body={"threshold": 55, "k_limit": 10, "lgf": 0.8, "review_cost": 25000, "prevention": 0.9, "mode": "online"},
        headers=auth,
    )
    checks.append(("Program/StrategyCostFrontier", st == 200 and "baseline_cost" in strat, f"feasible={strat.get('feasible')} baseline={strat.get('baseline_cost')}"))

    st, coh, _ = _req("/api/backend/api/v1/analytics/cohorts", headers=auth)
    checks.append(("Program/AnalyticsCohorts", st == 200 and coh.get("total_events", 0) >= 9, f"total={coh.get('total_events')} scored={coh.get('scored_events')}"))

    passed = sum(1 for _, ok, _ in checks if ok)
    for n, ok, d in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {n}: {d}")
    print(f"STRESS SUMMARY: {passed}/{len(checks)} checks PASSED")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
