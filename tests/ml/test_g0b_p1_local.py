"""G0b P1 local test suite: TC-03 through TC-07 (V01-V08, T01, FSC-03 tamper & temporal parity)."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys
from zoneinfo import ZoneInfo

import pytest

ROOT = Path(__file__).resolve().parents[2]
for rel in ("packages/domain", "packages/features", "services/api", "tests/ml"):
    candidate = str(ROOT / rel)
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from fraudshield_domain import (  # noqa: E402
    ACTION_APPROVE,
    ACTION_DECLINE,
    ACTION_REVIEW,
    ACTION_VERIFY,
    BundleActivationError,
    RegistryPointer,
    canonical_json_bytes,
    compute_content_hash,
    compute_release_envelope_hash,
    select_policy_decision,
    verify_and_activate_bundle,
)
from fraudshield_features import (  # noqa: E402
    FeatureQuarantineError,
    HistoricalEvent,
    LabelRecord,
    build_as_of_feature_vector,
    compute_prior_count_24h,
    filter_available_labels,
)
from fraudshield_serving import BundleRuntime  # noqa: E402
from oracle_reference import evaluate_oracle  # noqa: E402

BUNDLE_DIR = ROOT / "artifacts" / "manifests" / "g0b_poc_two_tree_v1"


def test_tc04_non_circular_manifest_approval_and_envelope() -> None:
    """TC-04: Freeze self-authored two-tree manifest, approval, and FSC-03 envelope without training."""
    manifest = json.loads((BUNDLE_DIR / "manifest.json").read_text(encoding="utf-8"))
    approval = json.loads((BUNDLE_DIR / "approval.json").read_text(encoding="utf-8"))
    envelope = json.loads((BUNDLE_DIR / "release_envelope.json").read_text(encoding="utf-8"))

    assert manifest["training_executed"] is False
    assert manifest["feature_order"] == ["amount", "prior_count_24h"]
    assert manifest["preprocess"] == "identity"
    assert manifest["calibrator"] == "identity"

    computed_content = compute_content_hash(manifest)
    assert manifest["content_hash"] == computed_content
    assert approval["target_hash"] == computed_content
    assert approval["maker_actor_id"] != approval["checker_actor_id"]
    assert approval["checker_actor_type"] == "HUMAN"
    assert approval["simulated"] is False

    # Adding mutable approval/deployment metadata must never mutate content_hash (non-circular FSC-03).
    manifest_with_mutable = dict(manifest)
    manifest_with_mutable["status"] = "ACTIVE"
    manifest_with_mutable["approvals"] = [approval]
    manifest_with_mutable["deployment_evidence"] = {"deployment_ref": "local-test"}
    assert compute_content_hash(manifest_with_mutable) == computed_content

    computed_env = compute_release_envelope_hash(envelope)
    assert envelope["release_envelope_hash"] == computed_env

    # Editing approval/deployment evidence changes envelope hash, not content_hash.
    changed_env = dict(envelope)
    changed_env["deployment_ref"] = "local-rebuild-2"
    assert compute_release_envelope_hash(changed_env) != computed_env
    assert manifest["content_hash"] == computed_content


@pytest.mark.parametrize(
    ("vector_id", "amount", "prior_count", "slots"),
    [
        ("V01", 99999.0, 2, 1),
        ("V01_zero", 0.0, 0, 1),
        ("V02", 100000.0, 2, 1),
        ("V03", 99999.0, 3, 1),
        ("V04", 100000.0, 3, 1),
    ],
)
def test_tc05_golden_vectors_v01_to_v04_parity(
    vector_id: str, amount: float, prior_count: int, slots: int
) -> None:
    """TC-05: Native XGBoost artifact matches independent pure-Python oracle within <= 1e-6."""
    runtime = BundleRuntime(environment="local")
    runtime.activate_from_directory(BUNDLE_DIR)

    actual = runtime.score_features(
        {"amount": amount, "prior_count_24h": prior_count},
        review_slots_available=slots,
    )
    expected = evaluate_oracle(
        vector_id=vector_id,
        amount=amount,
        prior_count_24h=prior_count,
        review_slots_available=slots,
    )

    assert actual.status == expected.status == "SCORED"
    assert actual.raw_margin is not None and expected.z is not None
    assert actual.probability is not None and expected.p is not None
    assert actual.risk_score is not None and expected.risk_score is not None
    assert abs(actual.raw_margin - expected.z) <= 1e-6
    assert abs(actual.probability - expected.p) <= 1e-6
    assert abs(actual.risk_score - expected.risk_score) <= 1e-4
    assert actual.risk_band == expected.risk_band
    assert actual.action == expected.action
    assert actual.clock_advance is True and actual.cursor_advance is True


def test_tc05_capacity_pause_v05_fault_v07_and_r03_tie_break() -> None:
    """TC-05 / R03 §14: V05 pause, V07 fault fallback, and VERIFY > REVIEW tie-break priority."""
    runtime = BundleRuntime(environment="local")
    runtime.activate_from_directory(BUNDLE_DIR)

    # V05: mandatory REVIEW with 0 slots -> PAUSED_CAPACITY, zero score/decision emitted.
    v05_actual = runtime.score_features(
        {"amount": 100000.0, "prior_count_24h": 3},
        review_slots_available=0,
    )
    v05_expected = evaluate_oracle(
        vector_id="V05",
        amount=100000.0,
        prior_count_24h=3,
        review_slots_available=0,
    )
    assert v05_actual.status == v05_expected.status == "PAUSED_CAPACITY"
    assert v05_actual.raw_margin is None and v05_actual.probability is None
    assert v05_actual.risk_score is None and v05_actual.risk_band is None and v05_actual.action is None
    assert v05_actual.clock_advance is False and v05_actual.cursor_advance is False

    # V07: known bundle with inference fault -> UNSCORED REVIEW when slot exists; pause when slot=0.
    v07_slot = runtime.score_features(
        {"amount": 50000.0, "prior_count_24h": 1},
        review_slots_available=1,
        inference_fault=True,
    )
    v07_expected = evaluate_oracle(
        vector_id="V07",
        amount=50000.0,
        prior_count_24h=1,
        review_slots_available=1,
        inference_fault=True,
    )
    assert v07_slot.status == v07_expected.status == "UNSCORED"
    assert v07_slot.action == v07_expected.action == ACTION_REVIEW
    assert v07_slot.raw_margin is None and v07_slot.probability is None and v07_slot.risk_score is None
    assert v07_slot.risk_band is None
    assert v07_slot.clock_advance is True and v07_slot.cursor_advance is True

    v07_noslot = runtime.score_features(
        {"amount": 50000.0, "prior_count_24h": 1},
        review_slots_available=0,
        inference_fault=True,
    )
    assert v07_noslot.status == "PAUSED_CAPACITY"
    assert v07_noslot.action is None and v07_noslot.raw_margin is None and v07_noslot.risk_band is None
    assert v07_noslot.clock_advance is False and v07_noslot.cursor_advance is False

    # R03 §14 tie-break: p=0.80 -> APPROVE=80, REVIEW=80, VERIFY=90, DECLINE=20; verify general validation & tie order.
    with pytest.raises(ValueError, match="review_slots_available"):
        select_policy_decision(prob=None, prior_count_24h=0, review_slots_available=True, inference_fault=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="review_slots_available"):
        select_policy_decision(prob=None, prior_count_24h=0, review_slots_available=-1, inference_fault=True)
    with pytest.raises(ValueError, match="prior_count_24h"):
        select_policy_decision(prob=0.5, prior_count_24h=2.5, review_slots_available=1)  # type: ignore[arg-type]

    # When p=0.10, APPROVE=10 (lowest); verify APPROVE < DECLINE tie at p=0.5 (APPROVE=50 == DECLINE=50): DECLINE wins over APPROVE.
    tie_half = select_policy_decision(prob=0.5, prior_count_24h=0, review_slots_available=1)
    assert tie_half.action == "DECLINE"
    # Verify _ACTION_TIE_PRIORITY explicitly prefers VERIFY before REVIEW (R03 §14 line 611).
    from fraudshield_domain import scoring as domain_scoring

    assert domain_scoring._ACTION_TIE_PRIORITY.index(ACTION_VERIFY) < domain_scoring._ACTION_TIE_PRIORITY.index(ACTION_REVIEW)
    assert domain_scoring._ACTION_TIE_PRIORITY.index(ACTION_DECLINE) < domain_scoring._ACTION_TIE_PRIORITY.index(ACTION_APPROVE)


@pytest.mark.parametrize(
    ("payload", "expected_code"),
    [
        ({"amount": -0.01, "prior_count_24h": 0}, "INVALID_NUMERIC_VALUE"),
        ({"amount": float("nan"), "prior_count_24h": 0}, "INVALID_NUMERIC_VALUE"),
        ({"amount": float("inf"), "prior_count_24h": 0}, "INVALID_NUMERIC_VALUE"),
        ({"amount": float("-inf"), "prior_count_24h": 0}, "INVALID_NUMERIC_VALUE"),
        ({"amount": 10**400, "prior_count_24h": 0}, "INVALID_NUMERIC_VALUE"),
        ({"amount": 1e40, "prior_count_24h": 0}, "INVALID_NUMERIC_VALUE"),
        ({"amount": 100.0, "prior_count_24h": True}, "INVALID_NUMERIC_VALUE"),
        ({"amount": 100.0, "prior_count_24h": -1}, "INVALID_NUMERIC_VALUE"),
        ({"amount": 100.0, "prior_count_24h": 1.5}, "INVALID_NUMERIC_VALUE"),
        ({"prior_count_24h": 0, "amount": 100.0}, "INVALID_FEATURE_SCHEMA"),
        ({"amount": 100.0, "prior_count_24h": 0, "fraud_label": 1}, "PROHIBITED_LABEL_INPUT"),
        ({"amount": 100.0, "prior_count_24h": 0, "is_fraud": 1}, "PROHIBITED_LABEL_INPUT"),
        ({"amount": 100.0, "prior_count_24h": 0, "label": 1}, "PROHIBITED_LABEL_INPUT"),
        ({"amount": 100.0, "prior_count_24h": 0, "source_truth": 1}, "PROHIBITED_LABEL_INPUT"),
        ({"amount": True, "prior_count_24h": 0}, "INVALID_NUMERIC_VALUE"),
    ],
)
def test_tc06_v06_invalid_and_prohibited_label_quarantine(payload: dict, expected_code: str) -> None:
    """TC-06: V06 malformed numerics, overflow, NaN/Inf, wrong key order, and prohibited labels are quarantined."""
    runtime = BundleRuntime(environment="local")
    runtime.activate_from_directory(BUNDLE_DIR)

    res = runtime.score_features(payload, review_slots_available=2)
    assert res.status == "INVALID"
    assert res.quarantine_code == expected_code
    assert res.raw_margin is None and res.probability is None and res.action is None
    assert res.clock_advance is False and res.cursor_advance is False


def test_tc06_t01_temporal_as_of_parity_and_profile_isolation() -> None:
    """TC-06: T01 exact 24h boundary, uncommitted/other-customer isolation, order 11=3 / 12=4, DST UTC, label lag."""
    runtime = BundleRuntime(environment="local")
    runtime.activate_from_directory(BUNDLE_DIR)

    ref_t = datetime(2026, 1, 2, 12, 0, 0, tzinfo=timezone.utc)
    history = [
        HistoricalEvent("profile_a", "cust_a", ref_t - timedelta(hours=24), 7, 50000.0),
        HistoricalEvent("profile_a", "cust_a", ref_t - timedelta(hours=23), 8, 50000.0),
        HistoricalEvent("profile_a", "cust_a", ref_t - timedelta(hours=1), 9, 50000.0),
        HistoricalEvent("profile_a", "cust_a", ref_t, 10, 50000.0),
        # Uncommitted event and different-customer event in same profile must be ignored.
        HistoricalEvent("profile_a", "cust_a", ref_t - timedelta(minutes=15), 100, 50000.0, committed=False),
        HistoricalEvent("profile_a", "cust_other", ref_t - timedelta(minutes=10), 101, 50000.0, committed=True),
        # Future order at same timestamp must be excluded when scoring order 11.
        HistoricalEvent("profile_a", "cust_a", ref_t, 12, 50000.0, committed=True),
        # Unrelated profile_b event for same customer ID must not leak into profile_a.
        HistoricalEvent("profile_b", "cust_a", ref_t - timedelta(minutes=30), 99, 25000.0),
    ]

    # Order 11 at ref_t: strictly 3 prior committed events (orders 8, 9, 10).
    assert compute_prior_count_24h(history, scope_id="profile_a", customer_id="cust_a", event_ts=ref_t, source_order=11) == 3
    res_11 = runtime.score_as_of_event(
        scope_id="profile_a",
        customer_id="cust_a",
        amount=99999.0,
        event_ts=ref_t,
        source_order=11,
        history_events=history,
        review_slots_available=2,
    )
    assert res_11.status == "SCORED"
    assert res_11.raw_margin is not None and abs(res_11.raw_margin - 0.0) <= 1e-6
    assert res_11.probability is not None and abs(res_11.probability - 0.5) <= 1e-6
    assert res_11.risk_band == "MEDIUM"
    assert res_11.action == "REVIEW"

    # Non-UTC ZoneInfo DST spring-forward test: exact 24 elapsed UTC hours, not wall-clock 24h.
    tz_ny = ZoneInfo("America/New_York")
    dst_event_ts = datetime(2026, 3, 8, 12, 0, tzinfo=tz_ny)  # 2026-03-08T16:00Z
    dst_before_ts = datetime(2026, 3, 7, 11, 30, tzinfo=tz_ny)  # 2026-03-07T16:30Z -> 23.5h prior (must include!)
    dst_hist = [HistoricalEvent("dst", "cust_dst", dst_before_ts, 1, 100.0)]
    assert compute_prior_count_24h(dst_hist, scope_id="dst", customer_id="cust_dst", event_ts=dst_event_ts, source_order=2) == 1

    # Naive timestamp and extra prohibited fields rejected cleanly.
    with pytest.raises(FeatureQuarantineError, match="timezone-aware"):
        build_as_of_feature_vector(
            scope_id="profile_a",
            customer_id="cust_a",
            amount=100.0,
            event_ts=datetime(2026, 1, 2, 12, 0, 0),
            source_order=11,
            history_events=[],
        )
    res_leaked_extra = runtime.score_as_of_event(
        scope_id="profile_a",
        customer_id="cust_a",
        amount=100.0,
        event_ts=ref_t,
        source_order=11,
        history_events=history,
        review_slots_available=1,
        extra_fields={"IS_FRAUD": 1},
    )
    assert res_leaked_extra.status == "INVALID" and res_leaked_extra.quarantine_code == "PROHIBITED_LABEL_INPUT"

    # Profile B isolation (count = 1 from order 99 -> A=-1, B=0 -> z=-1).
    res_b = runtime.score_as_of_event(
        scope_id="profile_b",
        customer_id="cust_a",
        amount=99999.0,
        event_ts=ref_t,
        source_order=11,
        history_events=history,
        review_slots_available=2,
    )
    assert res_b.raw_margin is not None and abs(res_b.raw_margin - (-1.0)) <= 1e-6
    assert res_b.action == ACTION_APPROVE

    # Commit order 11, remove pre-inserted synthetic 12 and score order 12 at same timestamp -> count=4.
    history_after_11 = [h for h in history if h.source_order != 12]
    history_after_11.append(HistoricalEvent("profile_a", "cust_a", ref_t, 11, 99999.0))
    assert compute_prior_count_24h(history_after_11, scope_id="profile_a", customer_id="cust_a", event_ts=ref_t, source_order=12) == 4
    res_12 = runtime.score_as_of_event(
        scope_id="profile_a",
        customer_id="cust_a",
        amount=99999.0,
        event_ts=ref_t,
        source_order=12,
        history_events=history_after_11,
        review_slots_available=2,
    )
    assert res_12.action == "REVIEW"

    # Label scheduled for t+1h is hidden at t and visible at t+1h.
    labels = [
        LabelRecord("profile_a", "cust_a", 10, 1, ref_t + timedelta(hours=1)),
        LabelRecord("profile_b", "cust_a", 99, 0, ref_t),
    ]
    assert filter_available_labels(labels, scope_id="profile_a", sim_clock=ref_t) == []
    released = filter_available_labels(labels, scope_id="profile_a", sim_clock=ref_t + timedelta(hours=1))
    assert len(released) == 1 and released[0].source_order == 10


def test_tc07_tampered_manifest_and_deployment_mismatch_v08(tmp_path: Path) -> None:
    """TC-07 / V08 / FSC-03: All tamper, self-approval, cross-binding, path escape, and CAS failures reject."""
    manifest = json.loads((BUNDLE_DIR / "manifest.json").read_text(encoding="utf-8"))
    approval = json.loads((BUNDLE_DIR / "approval.json").read_text(encoding="utf-8"))
    envelope = json.loads((BUNDLE_DIR / "release_envelope.json").read_text(encoding="utf-8"))
    artifact_hash = manifest["artifact_hash"]

    initial_pointer = RegistryPointer(
        environment="local",
        active_bundle_id="prior-bundle",
        active_content_hash="a" * 64,
        active_envelope_hash="b" * 64,
        revision=1,
    )

    # 1. Tampered manifest content_hash, self-approval, simulated, omitted actor type, wrong kind, wrong bundle_id, CAS mismatch.
    bad_manifest = deepcopy(manifest)
    bad_manifest["feature_order"] = ["prior_count_24h", "amount"]
    with pytest.raises(BundleActivationError, match="content_hash mismatch"):
        verify_and_activate_bundle(
            manifest=bad_manifest,
            approval=approval,
            envelope=envelope,
            verified_artifact_hash=artifact_hash,
            pointer=initial_pointer,
            expected_revision=1,
        )

    bad_self_approve = deepcopy(approval)
    bad_self_approve["checker_actor_id"] = bad_self_approve["maker_actor_id"]
    with pytest.raises(BundleActivationError, match="distinct"):
        verify_and_activate_bundle(
            manifest=manifest,
            approval=bad_self_approve,
            envelope=envelope,
            verified_artifact_hash=artifact_hash,
            pointer=initial_pointer,
            expected_revision=1,
        )

    for field, bad_val in [
        ("checker_actor_type", "SYSTEM"),
        ("checker_actor_type", None),
        ("simulated", True),
        ("target_kind", "POLICY"),
        ("result", "REJECTED"),
    ]:
        bad_app = deepcopy(approval)
        bad_app[field] = bad_val
        with pytest.raises(BundleActivationError):
            verify_and_activate_bundle(
                manifest=manifest,
                approval=bad_app,
                envelope=envelope,
                verified_artifact_hash=artifact_hash,
                pointer=initial_pointer,
                expected_revision=1,
            )

    bad_env = deepcopy(envelope)
    bad_env["release_envelope_hash"] = "c" * 64
    with pytest.raises(BundleActivationError, match="Release envelope hash mismatch"):
        verify_and_activate_bundle(
            manifest=manifest,
            approval=approval,
            envelope=bad_env,
            verified_artifact_hash=artifact_hash,
            pointer=initial_pointer,
            expected_revision=1,
        )

    # Mismatched bundle_id in envelope with valid envelope hash must still fail cross-binding.
    cross_env = deepcopy(envelope)
    cross_env["bundle_id"] = "other-bundle"
    cross_env["release_envelope_hash"] = compute_release_envelope_hash(cross_env)
    with pytest.raises(BundleActivationError, match="contradict"):
        verify_and_activate_bundle(
            manifest=manifest,
            approval=approval,
            envelope=cross_env,
            verified_artifact_hash=artifact_hash,
            pointer=initial_pointer,
            expected_revision=1,
        )

    with pytest.raises(BundleActivationError, match="revision mismatch"):
        verify_and_activate_bundle(
            manifest=manifest,
            approval=approval,
            envelope=envelope,
            verified_artifact_hash=artifact_hash,
            pointer=initial_pointer,
            expected_revision=99,
        )

    with pytest.raises(ValueError, match="string object keys"):
        canonical_json_bytes({float("nan"): 1})  # type: ignore[dict-item]

    assert initial_pointer.revision == 1 and initial_pointer.active_bundle_id == "prior-bundle"

    # 2. Bundle directory tamper checks: calibrator Q12 check, path escape, and artifact bytes mismatch.
    tampered_dir = tmp_path / "tampered_bundle"
    shutil.copytree(BUNDLE_DIR, tampered_dir)

    cal_manifest = deepcopy(manifest)
    cal_manifest["calibrator"] = "isotonic"
    cal_manifest["content_hash"] = compute_content_hash(cal_manifest)
    with pytest.raises(BundleActivationError, match="preprocess/calibrator"):
        (tampered_dir / "manifest.json").write_text(json.dumps(cal_manifest), encoding="utf-8")
        BundleRuntime(environment="local").activate_from_directory(tampered_dir)

    esc_manifest = deepcopy(manifest)
    esc_manifest["artifact_filename"] = "../outside.json"
    (tampered_dir / "manifest.json").write_text(json.dumps(esc_manifest), encoding="utf-8")
    with pytest.raises(BundleActivationError, match="escapes"):
        BundleRuntime(environment="local").activate_from_directory(tampered_dir)

    # Restore valid manifest/approval/envelope then tamper model artifact bytes.
    shutil.copy2(BUNDLE_DIR / "manifest.json", tampered_dir / "manifest.json")
    model_path = tampered_dir / "model.xgb.json"
    model_path.write_text(model_path.read_text(encoding="utf-8") + " ", encoding="utf-8")
    with pytest.raises(BundleActivationError, match="artifact hash"):
        BundleRuntime(environment="local").activate_from_directory(tampered_dir)

    # 3. Runtime deployed hash mismatch returns V08 PAUSED_UNAVAILABLE with zero fabricated score.
    runtime = BundleRuntime(environment="local")
    runtime.activate_from_directory(BUNDLE_DIR)
    prior_env = runtime.pointer.active_envelope_hash

    v08 = runtime.score_features(
        {"amount": 100000.0, "prior_count_24h": 2},
        review_slots_available=1,
        deployed_artifact_hash="0" * 64,
    )
    expected_v08 = evaluate_oracle(
        vector_id="V08",
        amount=100000.0,
        prior_count_24h=2,
        review_slots_available=1,
        deployment_verified=False,
    )
    assert v08.status == expected_v08.status == "PAUSED_UNAVAILABLE"
    assert v08.raw_margin is None and v08.probability is None and v08.action is None
    assert runtime.pointer.active_envelope_hash == prior_env


def test_p1_fastapi_poc_endpoint_smoke() -> None:
    """FastAPI adapter enforces StrictInt, health check, and 200/422/503 scoring contracts cleanly."""
    from fastapi.testclient import TestClient
    from fraudshield_serving.app import app

    expected_v04 = evaluate_oracle(
        vector_id="V04",
        amount=100000.0,
        prior_count_24h=3,
        review_slots_available=1,
    )

    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"
        assert health.json()["training_executed"] is False

        ok_resp = client.post(
            "/local/poc/score",
            json={"features": {"amount": 100000.0, "prior_count_24h": 3}, "review_slots_available": 1},
        )
        assert ok_resp.status_code == 200
        body = ok_resp.json()
        assert body["status"] == expected_v04.status == "SCORED"
        assert body["action"] == expected_v04.action == "REVIEW"
        assert expected_v04.p is not None and abs(body["probability"] - expected_v04.p) <= 1e-6

        paused_resp = client.post(
            "/local/poc/score",
            json={"features": {"amount": 100000.0, "prior_count_24h": 3}, "review_slots_available": 0},
        )
        assert paused_resp.status_code == 200
        assert paused_resp.json()["status"] == "PAUSED_CAPACITY"
        assert paused_resp.json()["risk_score"] is None

        invalid_resp = client.post(
            "/local/poc/score",
            json={"features": {"amount": -5.0, "prior_count_24h": 0}, "review_slots_available": 1},
        )
        assert invalid_resp.status_code == 422

        overflow_resp = client.post(
            "/local/poc/score",
            json={"features": {"amount": 1e40, "prior_count_24h": 0}, "review_slots_available": 1},
        )
        assert overflow_resp.status_code == 422

        bool_slot_resp = client.post(
            "/local/poc/score",
            json={"features": {"amount": 100000.0, "prior_count_24h": 3}, "review_slots_available": True},
        )
        assert bool_slot_resp.status_code == 422

        mismatch_resp = client.post(
            "/local/poc/score",
            json={
                "features": {"amount": 100000.0, "prior_count_24h": 2},
                "review_slots_available": 1,
                "deployed_artifact_hash": "0" * 64,
            },
        )
        assert mismatch_resp.status_code == 503


def test_tc03_isolated_serving_venv_parity() -> None:
    """TC-03 / E02: Isolated CPU serving venv builds cleanly without training deps and runs native V04 inference."""
    venv_dir = ROOT / "services" / "api" / ".venv"
    candidates = [venv_dir / "Scripts" / "python.exe", venv_dir / "bin" / "python"]
    venv_py = next((p for p in candidates if p.exists()), None)
    if venv_py is None:
        pytest.skip("Isolated services/api/.venv not present on this host")

    proc = subprocess.run(
        [str(venv_py), str(ROOT / "scripts" / "verify" / "verify-p1-serving.py")],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=True,
    )
    report = json.loads(proc.stdout)
    assert report["xgboost_version"] == "3.2.0"
    dist_names = {item["name"].lower() for item in report["licenses"]}
    assert "xgboost-cpu" in dist_names
    for forbidden in ("tensorflow", "keras", "torch", "streamlit", "mlflow", "pandas", "scikit-learn"):
        assert forbidden not in dist_names
    if sys.platform.startswith("linux"):
        assert report["site_packages_mb_decimal"] <= 200.0
    else:
        assert report["site_packages_mb_binary"] < 250.0
