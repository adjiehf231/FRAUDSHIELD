"""Regression tests for 360 audit S1/S2 remediations."""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
for candidate in (str(ROOT / "services" / "api"), str(ROOT / "packages" / "domain"), str(ROOT / "packages" / "features")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from fraudshield_api.db import DatabaseManager  # noqa: E402
from fraudshield_api.security import AuthJWTVerifier  # noqa: E402
from fraudshield_domain.eda_eval import FEATURE_NAMES  # noqa: E402
from fraudshield_domain.explainability import compute_additive_explanation  # noqa: E402


def test_fail_closed_when_runtime_mode_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("FS_RUNTIME_MODE", raising=False)
    monkeypatch.delenv("FS_API_JWT_SECRET", raising=False)
    monkeypatch.delenv("FS_API_DSN", raising=False)

    with pytest.raises(RuntimeError, match="FS_API_JWT_SECRET"):
        AuthJWTVerifier()

    with pytest.raises(RuntimeError, match="FS_API_DSN"):
        DatabaseManager()


def test_explainability_uses_served_features_only() -> None:
    res = compute_additive_explanation(
        status="SCORED",
        calibrated_p=0.82,
        amount=4_200_000.0,
        prior_count_24h=3,
    )
    names = [c.feature for c in res.contributions]
    assert names == ["amount", "prior_count_24h"]
    assert res.raw_margin is not None
    assert round(sum(c.contribution for c in res.contributions), 5) == round(res.raw_margin, 5)


def test_eda_features_exclude_synthetic_review_slots() -> None:
    assert "review_slots" not in FEATURE_NAMES


def test_explainability_treeshap_path() -> None:
    res = compute_additive_explanation(
        status="SCORED",
        calibrated_p=0.91,
        amount=5_000_000.0,
        prior_count_24h=4,
        booster_contribs={"amount": 1.45, "prior_count_24h": 0.92},
        base_margin=-0.12,
    )
    assert res.method == "TREESHAP_LOG_ODDS"
    assert res.raw_margin == round(-0.12 + 1.45 + 0.92, 6)
    assert [c.feature for c in res.contributions] == ["amount", "prior_count_24h"]
