"""Part 2 §17 — Evaluation orientation: the cost function.

Weighted euclidean distance between the system's recommendation vector and
the user's *actual* satisfaction, giving the project its meter: user
satisfaction -> error measurement -> ML recalibration of the coefficients
(the feedback loop of §14 step 13 / part 2 §10).
"""

from __future__ import annotations

import numpy as np

__all__ = ["WeightedEuclideanCost"]


class WeightedEuclideanCost:
    """Cost = || W_diag^{1/2} (s_sys - s_true) ||^2 (+ optional L2 penalty on
    the model's free weights, §12.1)."""

    def __init__(self, feature_weights, lam: float = 0.0):
        self.w = np.asarray(feature_weights, dtype=float).ravel()
        if np.any(self.w < 0):
            raise ValueError("feature weights must be >= 0")
        self.lam = float(lam)

    def distance(self, proposed, realized) -> float:
        p = np.asarray(proposed, dtype=float).ravel()
        r = np.asarray(realized, dtype=float).ravel()
        if p.size != self.w.size or r.size != self.w.size:
            raise ValueError("vector length mismatch with weights")
        diff = p - r
        return float(np.sqrt(np.sum(self.w * diff**2)))

    def loss(self, proposed, realized, model_weights=()) -> float:
        d2 = self.distance(proposed, realized) ** 2
        reg = self.lam * float(sum(np.sum(np.asarray(w, dtype=float) ** 2) for w in model_weights))
        return d2 + reg
