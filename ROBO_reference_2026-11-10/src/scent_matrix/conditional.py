"""§8.6 revision 2026-11-09 (finding RY-3) — conditional trauma masks with
an exact model-selection theory.

A conditional (temperature-dependent) trauma mask is a table
D ∈ R^{m×q} — the weight of trauma entry a at temperature level i — acting
on R^{m·q} = R^m ⊗ R^q as diag(vec D).  The review established:

- D is a *Kronecker* mask (c ⊗ ψ)  ⟺  rank D ≤ 1  (m+q−1 free parameters
  vs mq for a generic mask);
- D has *no physical×psychological interaction*  ⟺  all double differences
  D_{ia} − D_{ib} − D_{ja} + D_{jb} vanish (additive α_i + β_a);
- *gating* D = 1·d₁ᵀ + g·d₂ᵀ has rank rank[d₁ d₂]; it is Kronecker
  ⟺ d₁ ∥ d₂; a rank-1 Kronecker mask cψᵀ is a gating mask ⟺ c ∈ span(1, g);
- with only m = 2 temperature levels, gating and Kronecker are
  indistinguishable — distinguishing them requires m ≥ 3;
- three-class break-even (static / rank-1 / full) with per-user misfit cost
  L and selector cost σ_s:
  Kronecker-for-all beats static-for-all  ⟺  π₁ > (m−1)/L
  full-for-all beats Kronecker-for-all    ⟺  π₂ > (m−1)(q−1)/L
"""

from __future__ import annotations

import numpy as np

__all__ = [
    "ConditionalTraumaTable",
    "choose_conditional_model",
    "MIN_LEVELS_TO_DISTINGUISH",
]

MIN_LEVELS_TO_DISTINGUISH = 3  # gating vs Kronecker needs m >= 3


class ConditionalTraumaTable:
    """The m×q mask table D with its structural tests."""

    def __init__(self, D: np.ndarray, level_temperatures=None):
        self.D = np.asarray(D, dtype=float)
        if self.D.ndim != 2:
            raise ValueError("D must be an (levels x trauma) table")
        self.level_temperatures = (
            list(level_temperatures) if level_temperatures is not None
            else [float(i + 1) for i in range(self.D.shape[0])]
        )

    # -- structure tests ------------------------------------------------------
    @property
    def rank(self) -> int:
        return int(np.linalg.matrix_rank(self.D))

    def is_kronecker(self, tol: float = 1e-9) -> bool:
        """Kronecker mask ⟺ rank D ≤ 1."""
        return int(np.linalg.matrix_rank(self.D, tol=tol)) <= 1

    def has_interaction(self, tol: float = 1e-9) -> bool:
        """True iff genuine physical×psychological interaction exists, i.e.
        some double difference D_ia − D_ib − D_ja + D_jb is nonzero."""
        m, q = self.D.shape
        for i in range(m):
            for j in range(m):
                for a in range(q):
                    for b in range(q):
                        if abs(self.D[i, a] - self.D[i, b] - self.D[j, a] + self.D[j, b]) > tol:
                            return True
        return False

    def interaction_dimension(self) -> int:
        """The (m−1)(q−1) excess of a generic mask over the rank-1 family —
        how many genuinely new degrees of freedom interaction costs."""
        m, q = self.D.shape
        return (m - 1) * (q - 1)

    def is_gating(self, gate_vector=None, tol: float = 1e-8) -> bool | None:
        """Is D of the gating form 1·d₁ᵀ + g·d₂ᵀ for the given gate g?

        Returns None when the test is impossible: with m < MIN_LEVELS_TO_DISTINGUISH
        levels every table fits some gating form, so gating cannot be
        distinguished from Kronecker.
        """
        m = self.D.shape[0]
        if m < MIN_LEVELS_TO_DISTINGUISH:
            return None
        if gate_vector is None:
            raise ValueError("provide the gate g (e.g. sigma(T0 - T_i) per level)")
        g = np.asarray(gate_vector, dtype=float).ravel()
        if g.size != m:
            raise ValueError("gate vector length must equal the number of levels")
        # D is gating iff every trauma column D[:, a] = d1[a]·1 + d2[a]·g lies
        # in span(1, g): rank([1, g | D]) == rank([1, g])
        basis = np.column_stack([np.ones(m), g])
        augmented = np.column_stack([basis, self.D])
        return int(np.linalg.matrix_rank(basis, tol=tol)) == int(np.linalg.matrix_rank(augmented, tol=tol))

    def kronecker_factors(self):
        """If rank D ≤ 1, return (c, ψ) with D = c ψᵀ (up to scale)."""
        if not self.is_kronecker():
            return None
        u, s, vt = np.linalg.svd(self.D)
        c = u[:, 0] * np.sqrt(s[0])
        psi = vt[0] * np.sqrt(s[0])
        return c, psi


def choose_conditional_model(pi_static_only: float, pi_rank1: float, pi_full: float,
                             m: int, q: int, misfit_cost: float, selector_cost: float = 0.0) -> dict:
    """Three-class break-even (revision of §8.6).

    Users split: π_static_only have static masks, π_rank1 have rank-1
    (Kronecker-suitable) conditional masks, π_full need the full
    interaction table (π_full = 1 − π_static_only − π_rank1).  Additive unit
    parameter costs, per-user misfit cost ``misfit_cost`` for a user whose
    mask the model cannot represent, selector cost ``selector_cost``.
    """
    pi1, pi2 = pi_rank1, pi_full
    L = float(misfit_cost)
    if L <= 0:
        raise ValueError("misfit cost must be positive")
    # per-user additive costs: q params for static, m+q-1 for Kronecker, mq
    # for full; misfit L for each user the model cannot represent.
    costs = {
        "static": q + L * (pi1 + pi2),
        "kronecker": (m + q - 1) + L * pi2,
        "full": m * q,
    }
    decision = min(costs, key=costs.get)
    thresholds = {
        "kronecker_over_static": (m - 1) / L,
        "full_over_kronecker": (m - 1) * (q - 1) / L,
    }
    waste_per_user = (1.0 - pi1 - pi2) * (m - 1)
    return {
        "decision": decision,
        "costs": costs,
        "thresholds": thresholds,
        "wasted_dimensions_per_user_uniform": waste_per_user,
        "selector_tradeoff": (1 - pi1 - pi2) * (m - 1) + pi2 * (L - (m - 1) * (q - 1)) - selector_cost,
        "min_levels_to_distinguish_gating": MIN_LEVELS_TO_DISTINGUISH,
    }
