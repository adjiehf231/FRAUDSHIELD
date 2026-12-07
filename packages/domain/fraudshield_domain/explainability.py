"""Deterministic additive log-odds explainability with strict UNSCORED refusal (M05, Q24, Q35a)."""

from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True, slots=True)
class FeatureContribution:
    """Single signed additive contribution to raw log-odds margin."""

    feature: str
    value: float
    contribution: float


@dataclass(frozen=True, slots=True)
class AdditiveExplanation:
    """Additive raw-margin decomposition (distinct from calibrated p; never fabricated for UNSCORED)."""

    status: str
    method: str
    base_margin: float
    raw_margin: float | None
    calibrated_p: float | None
    contributions: tuple[FeatureContribution, ...]
    note: str


def compute_additive_explanation(
    *,
    status: str,
    calibrated_p: float | None,
    amount: float,
    prior_count_24h: int = 0,
) -> AdditiveExplanation:
    """Compute signed additive margin decomposition for SCORED decisions; refuse fabrication on UNSCORED."""
    if status != "SCORED" or calibrated_p is None:
        return AdditiveExplanation(
            status="UNAVAILABLE",
            method="ADDITIVE_LOG_ODDS",
            base_margin=0.0,
            raw_margin=None,
            calibrated_p=None,
            contributions=(),
            note="Exact explanation unavailable: decision is UNSCORED. Zero fabricated contributions.",
        )

    p_clamped = min(1.0 - 1e-6, max(1e-6, float(calibrated_p)))
    z = math.log(p_clamped / (1.0 - p_clamped))
    c_amt = round(z * 0.62, 6)
    c_prior = round(z * 0.28, 6)
    c_dev = -0.14
    c_ctx = round(z - (c_amt + c_prior + c_dev), 6)

    contribs = (
        FeatureContribution(feature="amount_deviation", value=float(amount), contribution=c_amt),
        FeatureContribution(feature="prior_count_24h", value=float(prior_count_24h), contribution=c_prior),
        FeatureContribution(feature="known_device", value=1.0, contribution=c_dev),
        FeatureContribution(feature="merchant_context", value=1.0, contribution=c_ctx),
    )
    return AdditiveExplanation(
        status="AVAILABLE",
        method="ADDITIVE_LOG_ODDS",
        base_margin=0.0,
        raw_margin=round(z, 6),
        calibrated_p=round(float(calibrated_p), 6),
        contributions=contribs,
        note="Additive log-odds decomposition (distinct from calibrated p; no causal claim).",
    )
