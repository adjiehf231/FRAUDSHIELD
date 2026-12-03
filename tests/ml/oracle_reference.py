"""Completely independent pure-Python reference oracle for G0b P1 (TC-04 / TC-05).

Zero imports from fraudshield_domain, fraudshield_features, fraudshield_serving, or xgboost.
Implements verbatim specification from G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md §03 lines 80-92.
"""

from dataclasses import dataclass
import math


@dataclass(frozen=True, slots=True)
class OracleExpected:
    """Full-precision independent expected output for golden vectors V01-V08."""

    vector_id: str
    status: str
    z: float | None
    p: float | None
    risk_score: float | None
    risk_band: str | None
    action: str | None
    clock_advance: bool
    cursor_advance: bool


def evaluate_oracle(
    *,
    vector_id: str,
    amount: float,
    prior_count_24h: int,
    review_slots_available: int,
    deployment_verified: bool = True,
    inference_fault: bool = False,
) -> OracleExpected:
    """Evaluate G0b §03 deterministic oracle directly from specification arithmetic."""
    if (
        isinstance(review_slots_available, bool)
        or not isinstance(review_slots_available, int)
        or review_slots_available < 0
    ):
        raise ValueError(f"review_slots_available must be non-negative int; got {review_slots_available!r}")

    if not deployment_verified:
        return OracleExpected(
            vector_id=vector_id,
            status="PAUSED_UNAVAILABLE",
            z=None,
            p=None,
            risk_score=None,
            risk_band=None,
            action=None,
            clock_advance=False,
            cursor_advance=False,
        )

    if isinstance(amount, bool) or not isinstance(amount, (int, float)):
        amount_valid = False
    else:
        try:
            amount_f = float(amount)
            amount_valid = math.isfinite(amount_f) and amount_f >= 0.0
        except OverflowError:
            amount_valid = False

    count_valid = not isinstance(prior_count_24h, bool) and isinstance(prior_count_24h, int) and prior_count_24h >= 0

    if not amount_valid or not count_valid:
        return OracleExpected(
            vector_id=vector_id,
            status="INVALID",
            z=None,
            p=None,
            risk_score=None,
            risk_band=None,
            action=None,
            clock_advance=False,
            cursor_advance=False,
        )

    if inference_fault:
        if review_slots_available > 0:
            return OracleExpected(
                vector_id=vector_id,
                status="UNSCORED",
                z=None,
                p=None,
                risk_score=None,
                risk_band=None,
                action="REVIEW",
                clock_advance=True,
                cursor_advance=True,
            )
        return OracleExpected(
            vector_id=vector_id,
            status="PAUSED_CAPACITY",
            z=None,
            p=None,
            risk_score=None,
            risk_band=None,
            action=None,
            clock_advance=False,
            cursor_advance=False,
        )

    tree_a = -1.0 if amount < 100000 else 1.0
    tree_b = 0.0 if prior_count_24h < 3 else 1.0
    z = tree_a + tree_b
    p = 1.0 / (1.0 + math.exp(-z))
    score = 100.0 * p

    if score < 30.0:
        band = "LOW"
    elif score < 60.0:
        band = "MEDIUM"
    elif score < 90.0:
        band = "HIGH"
    else:
        band = "CRITICAL"

    costs = {
        "APPROVE": 100.0 * p,
        "DECLINE": 100.0 * (1.0 - p),
        "VERIFY": 90.0,
        "REVIEW": 80.0,
    }
    if prior_count_24h >= 3:
        action = "REVIEW"
    else:
        # Tie-break order per R03 §14 (line 611): VERIFY -> REVIEW -> DECLINE -> APPROVE.
        action = min(("VERIFY", "REVIEW", "DECLINE", "APPROVE"), key=lambda a: costs[a])

    if action == "REVIEW" and review_slots_available <= 0:
        return OracleExpected(
            vector_id=vector_id,
            status="PAUSED_CAPACITY",
            z=None,
            p=None,
            risk_score=None,
            risk_band=None,
            action=None,
            clock_advance=False,
            cursor_advance=False,
        )

    return OracleExpected(
        vector_id=vector_id,
        status="SCORED",
        z=z,
        p=p,
        risk_score=score,
        risk_band=band,
        action=action,
        clock_advance=True,
        cursor_advance=True,
    )
