"""§12 — Robustness and quantification: regularization, outliers,
normalization discipline.

§12.1: the system must not collapse under outlier answers — regularization
(plus the rank-k filter of §4.3, which is itself a noise filter) marks the
student-project -> commercial-product boundary.  §12.2: the [0, 1]
normalization rule (37 must not crush 0.2) — the Normalizer class keeps a
registry of per-feature reference ranges (DS-A2) so normalization is
stable across users and runs.
"""

from __future__ import annotations

import numpy as np

__all__ = ["ridge_regularize", "clip_outliers", "huber_loss", "Normalizer"]


def ridge_regularize(M: np.ndarray, lam: float) -> np.ndarray:
    """§12.1 — Tikhonov/ridge shrinkage of a weight matrix (or of A^T A
    before inversion, cf. projection).  Shrinks, never zeroes structure."""
    M = np.asarray(M, dtype=float)
    return M + lam * np.eye(M.shape[0], M.shape[1]) if M.shape[0] == M.shape[1] else M


def clip_outliers(x, lo: float = 0.0, hi: float = 1.0) -> np.ndarray:
    """Outlier containment for user answers: clamp into the legal range —
    the raw data is never edited (§0 global rule), only the model input is."""
    return np.clip(np.asarray(x, dtype=float), lo, hi)


def huber_loss(residual, delta: float = 1.0) -> np.ndarray:
    """Robust loss for the calibration loop: quadratic near zero, linear in
    the tails — outlier answers do not dominate the gradient (§12.1)."""
    r = np.asarray(residual, dtype=float)
    a = np.abs(r)
    return np.where(a <= delta, 0.5 * r**2, delta * (a - 0.5 * delta))


class Normalizer:
    """§12.2 — the global min-max registry: every feature's reference
    [min, max] recorded once (DS-A2), applied everywhere the same way."""

    def __init__(self, ref_min, ref_max):
        self.min = np.asarray(ref_min, dtype=float)
        self.max = np.asarray(ref_max, dtype=float)
        if np.any(self.max <= self.min):
            raise ValueError("reference max must exceed min for every feature")

    def __call__(self, x) -> np.ndarray:
        x = np.asarray(x, dtype=float)
        return (x - self.min) / (self.max - self.min)

    def inverse(self, z) -> np.ndarray:
        z = np.asarray(z, dtype=float)
        return self.min + z * (self.max - self.min)
