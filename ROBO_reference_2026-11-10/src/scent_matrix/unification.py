"""The unification obstruction between the linear and bilinear final forms
(the formal machinery behind the additive S+E fusion decision).

Theorem map (paper §2 / session-4 results):
- degree obstruction: a scalar readout w^T S(x) can equal E(x) = x^T Q x
  identically only if both sides vanish (w^T A F = 0, w^T c = 0, Q+Q^T = 0)
- solvability with constant h = h0: iff w^T c = 0 and (F^T A^T w = 0 or
  (h0 != 0 and F^T A^T w in range(G^T)))
- structural ambiguity: {M : M h0 = v} has dimension k(p-1); identification
  of M needs p linearly independent h-observations (vector readouts) or >= kp
  spanning rank-one products (scalar readouts), plus rank G = k.
"""

from __future__ import annotations

import numpy as np

__all__ = ["BilinearUnification", "readout_solvability", "ambiguity_dimension"]


def ambiguity_dimension(k: int, p: int, dim_ker_GT: int = 0) -> int:
    """dim{M : M h0 = v} = k(p-1) for h0 != 0; the full solution set of the
    constant-h identity additionally carries dim ker(G^T)."""
    return k * (p - 1) + dim_ker_GT


def readout_solvability(A, F, c, G, w, h0) -> dict:
    """Exact solvability conditions of  w^T S(x) = f(x)^T M h0  (paper Thm 2.2)."""
    A, F, G = map(lambda X: np.asarray(X, dtype=float), (A, F, G))
    c = np.asarray(c, dtype=float).ravel()
    w = np.asarray(w, dtype=float).ravel()
    h0 = np.asarray(h0, dtype=float).ravel()
    b = F.T @ A.T @ w                       # the vector G^T (M h0) must equal
    cond_const = abs(float(w @ c)) < 1e-9
    b_zero = np.allclose(b, 0.0)
    in_range = False
    if b_zero:
        in_range = True
    else:
        # b in range(G^T) iff the system G^T y = b is consistent
        sol, *_ = np.linalg.lstsq(G.T, b, rcond=None)
        in_range = bool(np.allclose(G.T @ sol, b, atol=1e-9))
    solvable = cond_const and (b_zero or (np.linalg.norm(h0) > 0 and in_range))
    return {
        "solvable": bool(solvable),
        "constant_term_vanishes": bool(cond_const),
        "lhs_target_is_zero": bool(b_zero),
        "target_in_range_GT": bool(in_range),
        "h0_nonzero": bool(np.linalg.norm(h0) > 0),
    }


class BilinearUnification:
    """Carries the two final forms and tests their (im)possible unification."""

    def __init__(self, A, F, c, G, M=None, R=None):
        self.A = np.asarray(A, dtype=float)
        self.F = np.asarray(F, dtype=float)
        self.c = np.asarray(c, dtype=float).ravel()
        self.G = np.asarray(G, dtype=float)
        self.M = None if M is None else np.asarray(M, dtype=float)
        self.R = None if R is None else np.asarray(R, dtype=float)

    def S(self, x) -> np.ndarray:
        x = np.asarray(x, dtype=float).ravel()
        return self.A @ (self.F @ x) + self.c

    def E(self, x) -> float:
        """E(x) = x^T Q x with Q = G^T M R (needs M and R)."""
        if self.M is None or self.R is None:
            raise ValueError("E needs M and R")
        x = np.asarray(x, dtype=float).ravel()
        Q = self.G.T @ self.M @ self.R
        return float(x @ Q @ x)

    def degree_obstruction(self, w) -> dict:
        """Check the obstruction conditions for a candidate readout w:
        an identity w^T S(x) = E(x) forces w^T A F = 0 and w^T c = 0."""
        w = np.asarray(w, dtype=float).ravel()
        lhs_vec = self.F.T @ self.A.T @ w          # must be ~0 for an identity
        const = float(w @ self.c)                   # must be ~0
        forced_vanishing = bool(np.allclose(lhs_vec, 0, atol=1e-9) and abs(const) < 1e-9)
        return {
            "readout": w.tolist(),
            "identity_possible_only_trivially": forced_vanishing,
            "note": "if forced_vanishing holds, both sides of any identity are ~0 "
            "(paper Thm 2.1): additive/readout fusion is the only sound unification",
        }

    def fusion(self, x, weight_E: float = 1.0):
        """The sanctioned fusion: S + weight * E (additive, never identical)."""
        return self.S(x) + weight_E * self.E(x)
