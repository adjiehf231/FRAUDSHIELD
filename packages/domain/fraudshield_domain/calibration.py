"""Sigmoid calibration, ranking/calibration metrics, and Gate G4 evaluation helpers."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence


@dataclass(frozen=True, slots=True)
class G4EvaluationReport:
    """Frozen holdout evaluation summary for Gate G4 (ML-G1..G8)."""

    sample_count: int
    positive_count: int
    average_precision: float
    brier_score: float
    baseline_cost: float
    candidate_cost: float
    passed_g4: bool


def sigmoid_calibrate(raw_margin: float, *, slope: float = 1.0, intercept: float = 0.0) -> float:
    """Apply numerically stable sigmoid calibration mapping raw margin -> p in [0.0, 1.0]."""
    if not math.isfinite(raw_margin) or not math.isfinite(slope) or not math.isfinite(intercept):
        raise ValueError("Calibration inputs must be finite")
    z = slope * raw_margin + intercept
    if z >= 0:
        ez = math.exp(-z)
        return 1.0 / (1.0 + ez)
    ez = math.exp(z)
    return ez / (1.0 + ez)


def compute_brier_score(probs: Sequence[float], labels: Sequence[int]) -> float:
    """Compute Brier calibration score (lower is better, bounded [0, 1])."""
    if not probs or len(probs) != len(labels):
        raise ValueError("probs and labels must be non-empty and equal length")
    total = 0.0
    for p, y in zip(probs, labels):
        if not (0.0 <= p <= 1.0) or y not in (0, 1):
            raise ValueError("Invalid probability or binary label")
        total += (p - float(y)) ** 2
    return total / len(probs)


def compute_average_precision(probs: Sequence[float], labels: Sequence[int]) -> float:
    """Compute step-wise Precision-Recall AUC (AP) on frozen predictions."""
    if not probs or len(probs) != len(labels):
        raise ValueError("probs and labels must be non-empty and equal length")
    positives = sum(1 for y in labels if y == 1)
    if positives == 0:
        return 0.0
    paired = sorted(zip(probs, labels), key=lambda item: item[0], reverse=True)
    tp = 0
    ap = 0.0
    for idx, (_, y) in enumerate(paired, start=1):
        if y == 1:
            tp += 1
            ap += tp / idx
    return ap / positives


def evaluate_g4_holdout(
    *,
    probs: Sequence[float],
    labels: Sequence[int],
    amounts: Sequence[float],
    baseline_ap: float = 0.25,
    review_threshold: float = 0.5,
    review_cost: float = 25000.0,
    lgf: float = 0.8,
    prevention: float = 0.9,
) -> G4EvaluationReport:
    """Evaluate frozen holdout metrics against Gate G4 criteria (ML-G1..G8)."""
    if len(probs) != len(labels) or len(probs) != len(amounts) or not probs:
        raise ValueError("probs, labels, and amounts must be non-empty equal-length sequences")

    ap = compute_average_precision(probs, labels)
    brier = compute_brier_score(probs, labels)
    baseline_cost = sum(float(y) * float(amt) * lgf for y, amt in zip(labels, amounts))
    candidate_cost = 0.0
    for p, y, amt in zip(probs, labels, amounts):
        loss = float(y) * float(amt) * lgf
        if p >= review_threshold:
            candidate_cost += review_cost + loss * (1.0 - prevention)
        else:
            candidate_cost += loss

    passed = ap >= baseline_ap and brier <= 0.25 and candidate_cost <= baseline_cost
    return G4EvaluationReport(
        sample_count=len(probs),
        positive_count=sum(1 for y in labels if y == 1),
        average_precision=round(ap, 6),
        brier_score=round(brier, 6),
        baseline_cost=round(baseline_cost, 2),
        candidate_cost=round(candidate_cost, 2),
        passed_g4=passed,
    )
