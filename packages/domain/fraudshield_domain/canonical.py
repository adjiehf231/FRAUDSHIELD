"""Non-circular RFC-8785 canonical hashing and atomic bundle pointer CAS (R03 §28, FSC-03)."""

from dataclasses import dataclass
import hashlib
import json
import math
from typing import Any

CONTENT_EXCLUDED_FIELDS = frozenset(
    {"content_hash", "approvals", "checker_decision", "status", "deployment_evidence"}
)
APPROVAL_EXCLUDED_FIELDS = frozenset({"checker_decision", "approval_id"})
ENVELOPE_EXCLUDED_FIELDS = frozenset({"release_envelope_hash", "pointer", "status"})

CANONICAL_ENVELOPE_FIELDS = (
    "scope_id",
    "bundle_id",
    "content_hash",
    "approval_id",
    "approval_target_hash",
    "approval_result",
    "environment",
    "dataset_profile",
    "deployment_ref",
    "artifact_hash",
    "golden_report_hash",
    "verified_at",
)


class BundleActivationError(ValueError):
    """Raised when FSC-03 manifest, approval, or release envelope verification fails."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass
class RegistryPointer:
    """Mutable atomic pointer record holding the active verified envelope."""

    environment: str
    active_bundle_id: str | None
    active_content_hash: str | None
    active_envelope_hash: str | None
    revision: int = 0


def _assert_finite_tree(value: Any) -> None:
    """Reject non-finite floats and non-string mapping keys before JSON serialization."""
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"Non-finite float not permitted in canonical JSON: {value!r}")
        return
    if isinstance(value, dict):
        for k, v in value.items():
            if not isinstance(k, str):
                raise ValueError(f"Canonical JSON requires string object keys; got {type(k).__name__}")
            _assert_finite_tree(v)
        return
    if isinstance(value, (list, tuple)):
        for item in value:
            _assert_finite_tree(item)


def canonical_json_bytes(payload: Any) -> bytes:
    """Encode payload into sorted UTF-8 JSON bytes without non-finite floats."""
    _assert_finite_tree(payload)
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return encoded.encode("utf-8")


def sha256_hex(data: bytes) -> str:
    """Compute lowercase SHA-256 hex digest."""
    return hashlib.sha256(data).hexdigest()


def compute_content_hash(manifest: dict[str, Any]) -> str:
    """Compute immutable manifest content_hash excluding approval/deployment/mutable fields."""
    cleaned = {k: v for k, v in manifest.items() if k not in CONTENT_EXCLUDED_FIELDS}
    return sha256_hex(canonical_json_bytes(cleaned))


def compute_approval_target_hash(target_kind: str, target_payload: dict[str, Any]) -> str:
    """Compute immutable target_hash for BUNDLE (equals content_hash) or scoped objects."""
    if target_kind == "BUNDLE":
        return compute_content_hash(target_payload)
    cleaned = {k: v for k, v in target_payload.items() if k not in APPROVAL_EXCLUDED_FIELDS}
    return sha256_hex(canonical_json_bytes({"target_kind": target_kind, "payload": cleaned}))


def compute_release_envelope_hash(envelope: dict[str, Any]) -> str:
    """Compute immutable release_envelope_hash binding all 12 canonical FSC-03 fields."""
    missing = [
        field
        for field in CANONICAL_ENVELOPE_FIELDS
        if not isinstance(envelope.get(field), str) or not envelope[field].strip()
    ]
    if missing:
        raise BundleActivationError("ENVELOPE_INCOMPLETE", f"Missing/empty canonical envelope fields: {missing}")
    cleaned = {k: envelope[k] for k in CANONICAL_ENVELOPE_FIELDS if k not in ENVELOPE_EXCLUDED_FIELDS}
    return sha256_hex(canonical_json_bytes(cleaned))


def verify_and_activate_bundle(
    *,
    manifest: dict[str, Any],
    approval: dict[str, Any],
    envelope: dict[str, Any],
    verified_artifact_hash: str,
    pointer: RegistryPointer,
    expected_revision: int,
) -> RegistryPointer:
    """Verify non-circular content/approval/envelope bindings and execute CAS pointer swap."""
    bundle_id = manifest.get("bundle_id")
    if not isinstance(bundle_id, str) or not bundle_id.strip():
        raise BundleActivationError("INVALID_STATE", "Manifest bundle_id must be a non-empty string")

    computed_content_hash = compute_content_hash(manifest)
    if manifest.get("content_hash") != computed_content_hash:
        raise BundleActivationError("TARGET_HASH_MISMATCH", "Manifest content_hash mismatch")

    if manifest.get("artifact_hash") != verified_artifact_hash:
        raise BundleActivationError("DEPLOYMENT_MISMATCH", "Deployed artifact hash differs from manifest")

    if approval.get("target_kind") != "BUNDLE":
        raise BundleActivationError("FORBIDDEN", "Global bundle activation requires target_kind='BUNDLE'")

    approval_id = approval.get("approval_id")
    if not isinstance(approval_id, str) or not approval_id.strip():
        raise BundleActivationError("INVALID_STATE", "Approval approval_id must be a non-empty string")

    if approval.get("result") != "APPROVED":
        raise BundleActivationError("INVALID_STATE", "Bundle approval result is not APPROVED")

    if approval.get("target_hash") != computed_content_hash:
        raise BundleActivationError("TARGET_HASH_MISMATCH", "Approval target_hash does not match content_hash")

    maker_id = approval.get("maker_actor_id")
    checker_id = approval.get("checker_actor_id")
    if (
        not isinstance(maker_id, str)
        or not maker_id.strip()
        or not isinstance(checker_id, str)
        or not checker_id.strip()
        or maker_id == checker_id
    ):
        raise BundleActivationError("FORBIDDEN", "Maker and checker actors must be distinct non-empty IDs")

    # Positive allowlist guard: only non-simulated HUMAN checkers may approve global BUNDLE.
    if approval.get("checker_actor_type") != "HUMAN" or approval.get("simulated") is not False:
        raise BundleActivationError("FORBIDDEN", "Only non-simulated HUMAN checker may approve global BUNDLE")

    computed_envelope_hash = compute_release_envelope_hash(envelope)
    if envelope.get("release_envelope_hash") != computed_envelope_hash:
        raise BundleActivationError("DEPLOYMENT_MISMATCH", "Release envelope hash mismatch")

    if (
        envelope.get("bundle_id") != bundle_id
        or envelope.get("approval_id") != approval_id
        or envelope.get("content_hash") != computed_content_hash
        or envelope.get("approval_target_hash") != computed_content_hash
        or envelope.get("artifact_hash") != verified_artifact_hash
        or envelope.get("approval_result") != "APPROVED"
        or envelope.get("environment") != pointer.environment
    ):
        raise BundleActivationError("DEPLOYMENT_MISMATCH", "Envelope bindings contradict manifest, approval, or environment")

    if isinstance(expected_revision, bool) or not isinstance(expected_revision, int) or pointer.revision != expected_revision:
        raise BundleActivationError("VERSION_CONFLICT", "Active registry pointer revision mismatch")

    return RegistryPointer(
        environment=pointer.environment,
        active_bundle_id=bundle_id,
        active_content_hash=computed_content_hash,
        active_envelope_hash=computed_envelope_hash,
        revision=pointer.revision + 1,
    )
