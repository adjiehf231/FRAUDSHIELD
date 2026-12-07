"""Minimal local serving FastAPI entrypoint for G0b P1/P3 representative validation."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr

from fraudshield_domain import BundleActivationError

from .runtime import BundleRuntime

import os

_DEFAULT_BUNDLE_DIR = Path(
    os.environ.get("FS_BUNDLE_DIR")
    or str(Path(__file__).resolve().parents[3] / "artifacts" / "manifests" / "g0b_poc_two_tree_v1")
)

runtime = BundleRuntime(environment="local")
_startup_error: str | None = None


def initialize_runtime(bundle_dir: Path = _DEFAULT_BUNDLE_DIR) -> None:
    """Attempt fail-closed bundle activation on startup without crashing the API process."""
    global _startup_error
    if runtime.pointer.active_bundle_id is not None:
        return
    if not (bundle_dir / "manifest.json").exists():
        _startup_error = "MANIFEST_MISSING"
        return
    try:
        runtime.activate_from_directory(bundle_dir)
        _startup_error = None
    except (BundleActivationError, OSError, json.JSONDecodeError) as exc:
        _startup_error = exc.code if isinstance(exc, BundleActivationError) else "BUNDLE_LOAD_ERROR"


@asynccontextmanager
async def _lifespan(_: FastAPI) -> AsyncIterator[None]:
    initialize_runtime(_DEFAULT_BUNDLE_DIR)
    yield


class ScoreRequest(BaseModel):
    """Explicitly ordered G0b representative scoring request."""

    model_config = ConfigDict(extra="forbid")

    features: dict[str, Any] = Field(..., description="Ordered feature map [amount, prior_count_24h]")
    review_slots_available: StrictInt = Field(default=1, ge=0)
    deployed_artifact_hash: StrictStr | None = None


app = FastAPI(title="FRAUDSHIELD G0b PoC Serving API", version="0.1.0-g0b-p1", lifespan=_lifespan)


@app.get("/health")
def health() -> dict[str, Any]:
    """Return pinned bundle pointer state without exposing secrets."""
    initialize_runtime(_DEFAULT_BUNDLE_DIR)
    ptr = runtime.pointer
    return {
        "status": "ok" if ptr.active_bundle_id else "unloaded",
        "environment": ptr.environment,
        "active_bundle_id": ptr.active_bundle_id,
        "pointer_revision": ptr.revision,
        "startup_error": _startup_error,
        "training_executed": False,
    }


@app.post("/local/poc/score")
def score(req: ScoreRequest) -> dict[str, Any]:
    """Score representative features under strict validation, pinning, and capacity controls."""
    initialize_runtime(_DEFAULT_BUNDLE_DIR)
    res = runtime.score_features(
        req.features,
        review_slots_available=req.review_slots_available,
        deployed_artifact_hash=req.deployed_artifact_hash,
    )
    if res.status == "INVALID":
        raise HTTPException(
            status_code=422,
            detail={"code": res.quarantine_code or "VALIDATION_ERROR", "message": res.reason},
        )
    if res.status == "PAUSED_UNAVAILABLE":
        raise HTTPException(
            status_code=503,
            detail={"code": "DEPLOYMENT_MISMATCH", "message": res.reason},
        )
    return {
        "status": res.status,
        "bundle_id": res.bundle_id,
        "content_hash": res.content_hash,
        "envelope_hash": res.envelope_hash,
        "raw_margin": res.raw_margin,
        "probability": res.probability,
        "risk_score": res.risk_score,
        "risk_band": res.risk_band,
        "action": res.action,
        "clock_advance": res.clock_advance,
        "cursor_advance": res.cursor_advance,
        "reason": res.reason,
    }
