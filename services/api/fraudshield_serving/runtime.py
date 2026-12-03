"""Native XGBoost serving engine with FSC-03 manifest/approval/envelope verification."""

from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import xgboost as xgb

from fraudshield_domain import (
    BundleActivationError,
    PolicyDecision,
    RegistryPointer,
    select_policy_decision,
    sha256_hex,
    verify_and_activate_bundle,
)
from fraudshield_features import (
    FEATURE_ORDER,
    FeatureQuarantineError,
    HistoricalEvent,
    build_as_of_feature_vector,
    validate_raw_features,
)


@dataclass(frozen=True, slots=True)
class ServingResult:
    """Complete serving output combining validation, inference margin/prob, and policy action."""

    status: str
    bundle_id: str | None
    content_hash: str | None
    envelope_hash: str | None
    raw_margin: float | None
    probability: float | None
    risk_score: float | None
    risk_band: str | None
    action: str | None
    clock_advance: bool
    cursor_advance: bool
    quarantine_code: str | None = None
    reason: str = "OK"


class BundleRuntime:
    """Verified native XGBoost Booster runtime pinned to an FSC-03 active pointer."""

    def __init__(self, *, environment: str = "local") -> None:
        self._pointer = RegistryPointer(
            environment=environment,
            active_bundle_id=None,
            active_content_hash=None,
            active_envelope_hash=None,
            revision=0,
        )
        self._booster: xgb.Booster | None = None
        self._artifact_hash: str | None = None
        self._expected_feature_order: tuple[str, ...] = FEATURE_ORDER

    @property
    def pointer(self) -> RegistryPointer:
        return self._pointer

    def activate_from_directory(self, bundle_dir: Path, *, expected_revision: int | None = None) -> RegistryPointer:
        """Load, verify, and atomically activate a native bundle directory under FSC-03."""
        base_dir = bundle_dir.resolve()
        manifest = json.loads((base_dir / "manifest.json").read_text(encoding="utf-8"))
        approval = json.loads((base_dir / "approval.json").read_text(encoding="utf-8"))
        envelope = json.loads((base_dir / "release_envelope.json").read_text(encoding="utf-8"))

        if manifest.get("engine") != "xgboost":
            raise BundleActivationError("DEPLOYMENT_MISMATCH", f"Unsupported engine: {manifest.get('engine')!r}")
        if tuple(manifest.get("feature_order") or ()) != FEATURE_ORDER:
            raise BundleActivationError("FEATURE_VERSION_CONFLICT", "Manifest feature_order mismatch")
        if manifest.get("preprocess") != "identity" or manifest.get("calibrator") != "identity":
            raise BundleActivationError("DEPLOYMENT_MISMATCH", "Unsupported manifest preprocess/calibrator")

        artifact_name = manifest.get("artifact_filename")
        if not isinstance(artifact_name, str) or not artifact_name.strip():
            raise BundleActivationError("INVALID_STATE", "Manifest artifact_filename missing")
        artifact_path = (base_dir / artifact_name).resolve()
        if not artifact_path.is_relative_to(base_dir):
            raise BundleActivationError("DEPLOYMENT_MISMATCH", "Manifest artifact_filename escapes bundle directory")

        artifact_bytes = artifact_path.read_bytes()
        verified_artifact_hash = sha256_hex(artifact_bytes)

        next_pointer = verify_and_activate_bundle(
            manifest=manifest,
            approval=approval,
            envelope=envelope,
            verified_artifact_hash=verified_artifact_hash,
            pointer=self._pointer,
            expected_revision=self._pointer.revision if expected_revision is None else expected_revision,
        )

        # Verify model loads cleanly and its declared feature schema matches canonical order.
        booster = xgb.Booster()
        booster.load_model(bytearray(artifact_bytes))
        model_features = tuple(booster.feature_names or ())
        if model_features != FEATURE_ORDER:
            raise BundleActivationError(
                "FEATURE_VERSION_CONFLICT",
                f"Model feature_names {model_features} do not match expected {FEATURE_ORDER}",
            )

        self._booster = booster
        self._artifact_hash = verified_artifact_hash
        self._pointer = next_pointer
        return next_pointer

    def score_features(
        self,
        raw_features: dict[str, Any],
        *,
        review_slots_available: int,
        deployed_artifact_hash: str | None = None,
        inference_fault: bool = False,
    ) -> ServingResult:
        """Score pre-validated ordered feature dict under active bundle and capacity controls."""
        try:
            amount, prior_count = validate_raw_features(raw_features, expected_order=self._expected_feature_order)
        except FeatureQuarantineError as exc:
            return self._invalid_result(exc)

        if (
            self._booster is None
            or self._artifact_hash is None
            or (deployed_artifact_hash is not None and deployed_artifact_hash != self._artifact_hash)
        ):
            decision = select_policy_decision(
                prob=None,
                prior_count_24h=int(prior_count),
                review_slots_available=review_slots_available,
                deployment_verified=False,
            )
            return self._from_decision(decision, raw_margin=None, prob=None)

        if inference_fault:
            decision = select_policy_decision(
                prob=None,
                prior_count_24h=int(prior_count),
                review_slots_available=review_slots_available,
                deployment_verified=True,
                inference_fault=True,
            )
            return self._from_decision(decision, raw_margin=None, prob=None)

        matrix = xgb.DMatrix(
            np.array([[amount, prior_count]], dtype=np.float32),
            feature_names=list(self._expected_feature_order),
        )
        raw_margin = float(self._booster.predict(matrix, output_margin=True)[0])
        prob = float(self._booster.predict(matrix)[0])

        decision = select_policy_decision(
            prob=prob,
            prior_count_24h=int(prior_count),
            review_slots_available=review_slots_available,
            deployment_verified=True,
            inference_fault=False,
        )
        if decision.status == "PAUSED_CAPACITY":
            # Keep external response free of accepted scores/decisions when capacity paused (V05).
            return self._from_decision(decision, raw_margin=None, prob=None)
        return self._from_decision(decision, raw_margin=raw_margin, prob=prob)

    def score_as_of_event(
        self,
        *,
        scope_id: str,
        customer_id: str,
        amount: Any,
        event_ts: datetime,
        source_order: int,
        history_events: Iterable[HistoricalEvent],
        review_slots_available: int,
        extra_fields: dict[str, Any] | None = None,
        deployed_artifact_hash: str | None = None,
    ) -> ServingResult:
        """Compute point-in-time feature vector from history and score through native runtime."""
        try:
            amt, count = build_as_of_feature_vector(
                scope_id=scope_id,
                customer_id=customer_id,
                amount=amount,
                event_ts=event_ts,
                source_order=source_order,
                history_events=history_events,
                extra_fields=extra_fields,
            )
        except FeatureQuarantineError as exc:
            return self._invalid_result(exc)

        return self.score_features(
            {"amount": amt, "prior_count_24h": count},
            review_slots_available=review_slots_available,
            deployed_artifact_hash=deployed_artifact_hash,
        )

    def _invalid_result(self, exc: FeatureQuarantineError) -> ServingResult:
        return ServingResult(
            status="INVALID",
            bundle_id=self._pointer.active_bundle_id,
            content_hash=self._pointer.active_content_hash,
            envelope_hash=self._pointer.active_envelope_hash,
            raw_margin=None,
            probability=None,
            risk_score=None,
            risk_band=None,
            action=None,
            clock_advance=False,
            cursor_advance=False,
            quarantine_code=exc.code,
            reason=str(exc),
        )

    def _from_decision(self, decision: PolicyDecision, *, raw_margin: float | None, prob: float | None) -> ServingResult:
        return ServingResult(
            status=decision.status,
            bundle_id=self._pointer.active_bundle_id,
            content_hash=self._pointer.active_content_hash,
            envelope_hash=self._pointer.active_envelope_hash,
            raw_margin=raw_margin,
            probability=prob,
            risk_score=decision.risk_score,
            risk_band=decision.risk_band,
            action=decision.action,
            clock_advance=decision.clock_advance,
            cursor_advance=decision.cursor_advance,
            reason=decision.reason,
        )
