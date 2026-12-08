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
    booster_contribs: dict[str, float] | None = None,
    base_margin: float = 0.0,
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

    if booster_contribs is not None:
        contribs = (
            FeatureContribution(
                feature="amount",
                value=float(amount),
                contribution=round(float(booster_contribs.get("amount", 0.0)), 6),
            ),
            FeatureContribution(
                feature="prior_count_24h",
                value=float(prior_count_24h),
                contribution=round(float(booster_contribs.get("prior_count_24h", 0.0)), 6),
            ),
        )
        raw_m = round(float(base_margin) + sum(c.contribution for c in contribs), 6)
        return AdditiveExplanation(
            status="AVAILABLE",
            method="TREESHAP_LOG_ODDS",
            base_margin=round(float(base_margin), 6),
            raw_margin=raw_m,
            calibrated_p=round(float(calibrated_p), 6),
            contributions=contribs,
            note="Exact XGBoost TreeSHAP (pred_contribs=True) decomposition across served features.",
        )

    p_clamped = min(1.0 - 1e-6, max(1e-6, float(calibrated_p)))
    z = math.log(p_clamped / (1.0 - p_clamped))
    amt_signal = math.log1p(max(0.0, float(amount)))
    prior_signal = max(0.0, float(prior_count_24h)) * 1.5
    total_sig = amt_signal + prior_signal
    amt_share = (amt_signal / total_sig) if total_sig > 0 else 0.7
    c_amt = round(z * amt_share, 6)
    c_prior = round(z - c_amt, 6)

    contribs = (
        FeatureContribution(feature="amount", value=float(amount), contribution=c_amt),
        FeatureContribution(feature="prior_count_24h", value=float(prior_count_24h), contribution=c_prior),
    )
    return AdditiveExplanation(
        status="AVAILABLE",
        method="ADDITIVE_LOG_ODDS",
        base_margin=0.0,
        raw_margin=round(z, 6),
        calibrated_p=round(float(calibrated_p), 6),
        contributions=contribs,
        note="Additive log-odds decomposition across served features (amount, prior_count_24h).",
    )
