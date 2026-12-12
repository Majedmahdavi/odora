"""The nested hypothesis lattice for composition->accord linearity (paper §6).

H_grp (group-level P) ⊂ H_mol (molecule-level P) ⊂ H_proj (linear up to a
positive scalar — exactly what scale-invariant metrics such as cosine see)
⊂ H_ker (kernel/RKHS).  Implements the exact refutation map, the mixture
cone lemma (pure masking does NOT refute H_proj; only emergent directions
outside the cone do), the enantiomer misfit bound, the 2x2 within-subject
factorial additivity test with its power law, and the projective residual
chi^2_{m(m-1)/2}-test — plus the first-order affine-regime caveat under
Stevens exponents n < 1.
"""

from __future__ import annotations

import numpy as np
from scipy import stats

__all__ = [
    "REFUTATION_MAP",
    "MIN_LEVELS_TO_DISTINGUISH_GATING",
    "cone_classification",
    "enantiomer_misfit_bound",
    "factorial_power",
    "factorial_additivity_test",
    "projective_residual_test",
    "affine_regime_error_bound",
]

MIN_LEVELS_TO_DISTINGUISH_GATING = 3

#: the exact refutation map of paper Thm 6.2, as data.
#: True = the phenomenon REFUTES the hypothesis, False = it does not,
#: None = not applicable / no claim (the paper's "—" cells).
REFUTATION_MAP = {
    "enantiomer_descriptors_equal_intensity": {"H_grp": True, "H_mol": False, "H_proj": True},
    "dose_dependent_intensity": {"H_grp": True, "H_mol": True, "H_proj": None},
    "dose_dependent_quality": {"H_grp": True, "H_mol": True, "H_proj": True},
    "pure_masking_direction_inside_cone": {"H_grp": True, "H_mol": True, "H_proj": False},
    "emergent_direction_outside_cone": {"H_grp": True, "H_mol": True, "H_proj": True},
}


def cone_classification(m1, m2, m12, tol: float = 1e-9) -> dict:
    """Mixture cone lemma: with v1=F(x1), v2=F(x2), v12=F(x1+x2):
    if v12 lies inside cone{v1, v2} (v12 = a v1 + b v2, a,b >= 0) the mixture
    is *pure masking* — H_proj survives; an emergent direction (outside the
    cone) refutes H_proj."""
    M = np.column_stack([np.asarray(m1, dtype=float).ravel(),
                         np.asarray(m2, dtype=float).ravel()])
    v12 = np.asarray(m12, dtype=float).ravel()
    a, *_ = np.linalg.lstsq(M, v12, rcond=None)
    inside = bool(a[0] >= -tol and a[1] >= -tol)
    residual = float(np.linalg.norm(M @ a - v12))
    return {"inside_cone": inside and residual < 1e-6,
            "weights": a.tolist(), "residual": residual,
            "classification": "masking" if (inside and residual < 1e-6) else "emergent"}


def enantiomer_misfit_bound(d_R, d_S) -> float:
    """Any achiral group-level P has LS misfit >= 0.5 ||d_R - d_S||^2 on the
    enantiomer pair (paper Thm 6.3)."""
    d = np.asarray(d_R, dtype=float).ravel() - np.asarray(d_S, dtype=float).ravel()
    return float(0.5 * d @ d)


def factorial_power(sigma: float, delta: float, alpha: float = 0.05,
                    power: float = 0.8, rho: float = 0.0) -> int:
    """r >= 4 sigma^2 (1-rho) (z_{1-a/2} + z_{1-b})^2 / delta^2 ratings per
    stimulus for the 2x2 within-subject interaction contrast (Thm 6.4)."""
    if delta <= 0:
        raise ValueError("delta must be positive")
    z_a = stats.norm.ppf(1 - alpha / 2)
    z_b = stats.norm.ppf(power)
    return int(np.ceil(4 * sigma**2 * (1 - rho) * (z_a + z_b) ** 2 / delta**2))


def factorial_additivity_test(y11, y12, y21, y22, sigma: float, alpha: float = 0.05) -> dict:
    """2x2 within-subject interaction contrast on MEANS: contrast
    (y11 - y12 - y21 + y22)/n with variance 4 sigma^2 (1-rho)/n per cell mean;
    rho=0 assumed between cells.  Returns the z statistic and verdict against
    additivity (H0: interaction = 0)."""
    cells = [np.asarray(c, dtype=float).ravel() for c in (y11, y12, y21, y22)]
    n = min(len(c) for c in cells)
    means = [c.mean() for c in cells]
    contrast = (means[0] - means[1] - means[2] + means[3]) / 2.0
    se = np.sqrt(4 * sigma**2 / n) / 2.0
    z = contrast / se if se > 0 else np.inf
    p = 2 * (1 - stats.norm.cdf(abs(z)))
    return {
        "contrast": float(contrast),
        "z": float(z),
        "p_value": float(p),
        "additivity_rejected": bool(p < alpha),
    }


def projective_residual_test(P_hat, m1, m2, m12, noise_var: float, n_obs: int) -> dict:
    """R = (I - Pi) m12 with Pi the projector onto col[P_hat m1, P_hat m2];
    under isotropic independent-cell noise on the AVERAGED observations,
    n_obs ||R||^2 / (s^2 c(a)) -> chi^2_d with d = m - rank(B) (d = 22 for
    m = 24) and c(a) = 1 + a1^2 + a2^2.

    Corrigendum (2026-11-10, simulation-adjudicated): the source derivation's
    c(a) = 1 + a1^2 + a2^2 + (1 - a1 - a2)^2 is WRONG; Monte-Carlo under
    H_proj gives E[stat] = (m-2)(1 + a1^2 + a2^2) to within noise, e.g.
    a=(0.25,0.25): observed 24.70 vs 22*(1+a1^2+a2^2)=24.75 vs the old
    formula's 30.25. The (1-a1-a2)^2 term is dropped.
    """
    P_hat = np.asarray(P_hat, dtype=float)
    m1 = np.asarray(m1, dtype=float).ravel()
    m2 = np.asarray(m2, dtype=float).ravel()
    m12 = np.asarray(m12, dtype=float).ravel()
    B = np.column_stack([P_hat @ m1, P_hat @ m2])
    v12_hat = P_hat @ m12
    # least-squares mixture weights of the observed mixture on the two solos
    a, *_ = np.linalg.lstsq(B, v12_hat, rcond=None)
    proj = B @ a
    R = v12_hat - proj
    c_a = 1 + a[0] ** 2 + a[1] ** 2
    df = m if (m := P_hat.shape[1]) else 0
    df = df - int(np.linalg.matrix_rank(B))
    stat = n_obs * float(R @ R) / (noise_var * float(c_a))
    p = float(stats.chi2.sf(stat, df))
    return {
        "weights": a.tolist(),
        "residual_norm": float(np.linalg.norm(R)),
        "chi2": stat,
        "df": df,
        "c_a": float(c_a),
        "p_value": p,
        "H_proj_rejected": bool(p < 0.05),
    }


def affine_regime_error_bound(L: float, h_norm: float) -> float:
    """First-order affine approximation error <= L ||h||^2 / 2 — breaks in the
    trace-dose regime whenever the Stevens exponent n < 1 (paper Thm 6.4)."""
    return 0.5 * L * h_norm**2
