"""§14 step 13 + part 2 §10 — the ML calibration loop: gradient descent
fills the skeleton's free numbers.

Mathematics builds the skeleton; ML finds the best numbers for the empty
slots: coupling coefficients (alpha, beta), subsystem weights w1..w3,
mask entries, affinity/hormone-matrix entries.  The calibrator optimizes
exactly those knobs against user data through the weighted-euclidean cost
(§17) with numerical-gradient descent (a plain GD loop, plus an optional
scipy L-BFGS accelerator — the *structure* is never touched, only the
numbers inside it: "without structure ML is a lost black box; without ML
the structure is a driverless machine").
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

__all__ = ["GradientDescentCalibrator", "ParameterBundle"]


@dataclass
class ParameterBundle:
    """The free numbers of the skeleton that ML is allowed to tune."""

    names: list[str]
    values: np.ndarray

    @classmethod
    def build(cls, **named_values) -> "ParameterBundle":
        names = list(named_values.keys())
        return cls(names, np.array([float(v) for v in named_values.values()], dtype=float))

    def as_dict(self) -> dict:
        return dict(zip(self.names, self.values))


@dataclass
class GradientDescentCalibrator:
    """Plain gradient-descent calibration over a scalarizable objective.

    Revision 2026-11-09 (finding RY-5, architecture §14 step-13 revision):
    calibrate temperature-slope parameters k against **raw scores**, never
    against scale-invariant metrics such as cosine similarity — under cosine
    invariance only k₁−k₂ is identifiable (and nothing at all when all k_j
    are equal), because rescaling every g_j by the same factor leaves the
    cosine unchanged.
    """

    objective: object  # callable(params: np.ndarray) -> float
    lr: float = 0.05
    max_steps: int = 300
    tol: float = 1e-8
    history: list = field(default_factory=list)

    def numerical_gradient(self, theta: np.ndarray, h: float = 1e-6) -> np.ndarray:
        g = np.zeros_like(theta)
        for i in range(theta.size):
            up, dn = theta.copy(), theta.copy()
            up[i] += h
            dn[i] -= h
            g[i] = (self.objective(up) - self.objective(dn)) / (2 * h)
        return g

    def fit(self, theta0: np.ndarray, track: bool = True) -> dict:
        theta = np.asarray(theta0, dtype=float).copy()
        for step in range(self.max_steps):
            g = self.numerical_gradient(theta)
            theta_new = theta - self.lr * g
            if track:
                self.history.append(float(self.objective(theta)))
            if np.linalg.norm(theta_new - theta) < self.tol:
                theta = theta_new
                break
            theta = theta_new
        return {"theta": theta, "steps": step + 1, "final_loss": float(self.objective(theta)), "history": self.history}


# ---------------------------------------------------------------------------
# finding RY-5: what temperature/calibration data can identify at all
# ---------------------------------------------------------------------------

def temperature_identifiability_report(temps_C, B_values, T_ref: float = 25.0) -> dict:
    """Which physical parameters the data can identify (paper §3.3):
    - only-branch data (all T <= T_ref, or all T > T_ref): the synergy s is
      absent from the model on the cold branch and unidentifiable on single
      branches separated from the hinge only by scale;
    - constant B (or B == 1): only the product s(B-1) enters — s is
      confounded with B;
    - scale-invariant metrics (cosine) identify at most differences k_i - k_j
      (and nothing when all k_j are equal): calibrate against raw scores.
    """
    import numpy as np

    T = np.asarray(temps_C, dtype=float).ravel()
    B = np.asarray(B_values, dtype=float).ravel()
    if T.size == 0 or B.size != T.size:
        raise ValueError("temps and B must align and be non-empty")
    all_cold = bool(np.all(T <= T_ref))
    b_constant = bool(np.ptp(B) < 1e-12)
    return {
        "single_branch_cold_only": all_cold,
        "synergy_identifiable": not all_cold and not b_constant,
        "b_constant_only_product_identified": b_constant and not all_cold,
        "metric_caveat": "cosine/scale-invariant metrics identify only k_i - k_j; "
        "use raw scores to calibrate k",
        "verdict": (
            "s unidentifiable: cold-branch-only data never engages the hinge"
            if all_cold
            else ("only the product s(B-1) is identified (constant B)"
                  if b_constant
                  else "both k and s identifiable from raw scores")
        ),
    }
