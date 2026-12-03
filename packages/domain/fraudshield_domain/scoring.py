"""Domain scoring bands, expected-cost action policy, and conditional capacity guards (R03 §14, §27; G0b §03)."""

from dataclasses import dataclass
import math

RISK_LOW = "LOW"
RISK_MEDIUM = "MEDIUM"
RISK_HIGH = "HIGH"
RISK_CRITICAL = "CRITICAL"

ACTION_APPROVE = "APPROVE"
ACTION_VERIFY = "VERIFY"
ACTION_REVIEW = "REVIEW"
ACTION_DECLINE = "DECLINE"

STATUS_SCORED = "SCORED"
STATUS_UNSCORED = "UNSCORED"
STATUS_PAUSED_CAPACITY = "PAUSED_CAPACITY"
STATUS_PAUSED_UNAVAILABLE = "PAUSED_UNAVAILABLE"

# Tie-breaking priority per R03 §14 (line 611): VERIFY -> REVIEW -> DECLINE -> APPROVE.
_ACTION_TIE_PRIORITY = (ACTION_VERIFY, ACTION_REVIEW, ACTION_DECLINE, ACTION_APPROVE)


@dataclass(frozen=True, slots=True)
class PolicyDecision:
    """Result of policy evaluation under deployment, fault, and capacity guards."""

    status: str
    risk_score: float | None
    risk_band: str | None
    action: str | None
    expected_costs: dict[str, float] | None
    clock_advance: bool
    cursor_advance: bool
    reason: str
    mandatory_review_triggered: bool = False


def classify_risk_band(score: float) -> str:
    """Classify unrounded risk score in [0, 100] into canonical R03/G0b risk bands."""
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
        raise ValueError(f"Risk score must be a finite number; got {score!r}")
    if score < 0.0 or score > 100.0:
        raise ValueError(f"Risk score must lie in [0, 100]; got {score!r}")
    if score < 30.0:
        return RISK_LOW
    if score < 60.0:
        return RISK_MEDIUM
    if score < 90.0:
        return RISK_HIGH
    return RISK_CRITICAL


def compute_action_costs(prob: float) -> dict[str, float]:
    """Compute canonical expected action costs EC(a) for G0b oracle/policy matrix."""
    if isinstance(prob, bool) or not isinstance(prob, (int, float)) or not math.isfinite(prob):
        raise ValueError(f"Probability must be finite; got {prob!r}")
    if prob < 0.0 or prob > 1.0:
        raise ValueError(f"Probability must lie in [0.0, 1.0]; got {prob!r}")
    return {
        ACTION_APPROVE: 100.0 * prob,
        ACTION_DECLINE: 100.0 * (1.0 - prob),
        ACTION_VERIFY: 90.0,
        ACTION_REVIEW: 80.0,
    }


def select_policy_decision(
    *,
    prob: float | None,
    prior_count_24h: int,
    review_slots_available: int,
    deployment_verified: bool = True,
    inference_fault: bool = False,
) -> PolicyDecision:
    """Evaluate action policy with strict deployment, fault, and capacity controls."""
    if isinstance(prior_count_24h, bool) or not isinstance(prior_count_24h, int) or prior_count_24h < 0:
        raise ValueError(f"prior_count_24h must be non-negative int; got {prior_count_24h!r}")
    if isinstance(review_slots_available, bool) or not isinstance(review_slots_available, int) or review_slots_available < 0:
        raise ValueError(f"review_slots_available must be non-negative int; got {review_slots_available!r}")

    if not deployment_verified:
        return PolicyDecision(
            status=STATUS_PAUSED_UNAVAILABLE,
            risk_score=None,
            risk_band=None,
            action=None,
            expected_costs=None,
            clock_advance=False,
            cursor_advance=False,
            reason="DEPLOYMENT_MISMATCH",
        )

    if inference_fault:
        if review_slots_available > 0:
            return PolicyDecision(
                status=STATUS_UNSCORED,
                risk_score=None,
                risk_band=None,
                action=ACTION_REVIEW,
                expected_costs=None,
                clock_advance=True,
                cursor_advance=True,
                reason="INFERENCE_FAULT_UNSCORED_REVIEW",
                mandatory_review_triggered=True,
            )
        return PolicyDecision(
            status=STATUS_PAUSED_CAPACITY,
            risk_score=None,
            risk_band=None,
            action=None,
            expected_costs=None,
            clock_advance=False,
            cursor_advance=False,
            reason="INFERENCE_FAULT_NO_REVIEW_SLOT",
            mandatory_review_triggered=True,
        )

    if prob is None:
        raise ValueError("Probability must be supplied when inference succeeds")

    costs = compute_action_costs(prob)
    score = 100.0 * prob
    band = classify_risk_band(score)
    mandatory_review = prior_count_24h >= 3

    if mandatory_review:
        chosen_action = ACTION_REVIEW
    else:
        chosen_action = min(_ACTION_TIE_PRIORITY, key=lambda act: costs[act])

    if chosen_action == ACTION_REVIEW and review_slots_available <= 0:
        # V05 / F-C01: suppress score/decision emission and halt cursor/clock advance.
        return PolicyDecision(
            status=STATUS_PAUSED_CAPACITY,
            risk_score=None,
            risk_band=None,
            action=None,
            expected_costs=None,
            clock_advance=False,
            cursor_advance=False,
            reason="PAUSED_CAPACITY",
            mandatory_review_triggered=mandatory_review,
        )

    return PolicyDecision(
        status=STATUS_SCORED,
        risk_score=score,
        risk_band=band,
        action=chosen_action,
        expected_costs=costs,
        clock_advance=True,
        cursor_advance=True,
        reason="MANDATORY_REVIEW" if mandatory_review else "MIN_EXPECTED_COST",
        mandatory_review_triggered=mandatory_review,
    )
