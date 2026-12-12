"""§7 — Temperature as context: the scaling operator, Hadamard/column
scaling, the project's reference worked example, continuous A(T), and
penalty functions.

§7.2 decision: temperature is an *operator* on the base matrix, never one
matrix per temperature.  c(T) is an m-vector; A' = A . diag(c), i.e. column
j scales by c_j — equivalent to broadcasting a Hadamard product over all
rows.  §7.4: entries of A are themselves functions of the continuous
variable T (exponential evaporation from vapor-pressure physics); cold/hot
matrices are just two samples of A(T).  §7.5: penalty entries c_j < 0 are
the only place the architecture leaves [0, 1].
"""

from __future__ import annotations

import numpy as np

__all__ = ["TemperatureOperator", "ExponentialEvaporation", "C_HOT", "C_COLD"]

# §7.2 / §7.3 reference vectors of the worked example
# (feature order: [sillage/projection, longevity])
C_HOT = np.array([1.5, 0.5])    # 40 C: sillage boosted 1.5x, longevity halved
C_COLD = np.array([0.4, 1.2])   # 5 C: sillage damped, longevity preserved


class ExponentialEvaporation:
    """§7.4 — c_j(T) as (piecewise) exponential evaporation functions.

    Log-linear interpolation between vapor-pressure anchor points: within
    each anchor segment c_j(T) = c_a * exp(k_seg (T - T_a)), an exponential
    evaporation function per segment whose slopes come from the anchors
    (ln c is linear in T).  Hits every anchor exactly; cold/hot matrices of
    the worked example are exact samples of this continuous A(T).
    """

    def __init__(self, anchors_T, anchors_c, T_ref: float | None = None):
        self.T = np.asarray(anchors_T, dtype=float)
        self.C = np.asarray(anchors_c, dtype=float)  # shape (len(T), m)
        if self.C.shape[0] != self.T.size:
            raise ValueError("anchors must align")
        if np.any(self.C <= 0):
            raise ValueError("exponential model needs positive anchors (use explicit penalty entries instead)")
        order = np.argsort(self.T)
        self.T, self.C = self.T[order], self.C[order]
        # segment slopes k_seg = d(ln c)/dT between consecutive anchors
        dln = np.log(self.C[1:]) - np.log(self.C[:-1])
        dT = np.diff(self.T)[:, None]
        self.k_segments = dln / dT  # (segments, m)
        # single representative least-squares slope (reporting/diagnostics)
        log_ratio = np.log(self.C / self.C[0])
        ddT = (self.T - self.T[0])[:, None]
        self.k, *_ = np.linalg.lstsq(ddT, log_ratio, rcond=None)
        self.c_ref = self.C[0]
        self.T_ref = float(T_ref if T_ref is not None else self.T[0])

    def __call__(self, T: float) -> np.ndarray:
        T = float(T)
        if T <= self.T[0]:
            return self.C[0] * np.exp(self.k_segments[0] * (T - self.T[0]))
        if T >= self.T[-1]:
            return self.C[-1] * np.exp(self.k_segments[-1] * (T - self.T[-1]))
        i = int(np.searchsorted(self.T, T)) - 1
        return self.C[i] * np.exp(self.k_segments[i] * (T - self.T[i]))


class TemperatureOperator:
    """§7.2 — diag(c) applied as A' = A . diag(c) (column scaling).

    Rules of §7.5 for entries of c:  c_j > 1 boost, 0 < c_j < 1 damp,
    c_j = 0 remove, c_j < 0 active penalty (off-note).
    """

    def __init__(self, c: np.ndarray):
        self.c = np.asarray(c, dtype=float).ravel()

    @classmethod
    def from_evaporation(cls, model: ExponentialEvaporation, T: float) -> "TemperatureOperator":
        return cls(model(T))

    def apply_to_matrix(self, A) -> np.ndarray:
        """A(T) = A . diag(c(T)) — equivalently A ⊙ broadcast(c) (Hadamard)."""
        A = np.asarray(A, dtype=float)
        if A.shape[1] != self.c.size:
            raise ValueError("c must have one entry per feature column")
        return A * self.c[None, :]          # Hadamard broadcast
        # (identical to A @ np.diag(self.c) — column scaling)

    def apply_to_vector(self, u) -> np.ndarray:
        """Scale a user-need vector componentwise (used when context reshapes
        the *need* rather than the catalog)."""
        u = np.asarray(u, dtype=float).ravel()
        if u.size != self.c.size:
            raise ValueError("vector length mismatch")
        return u * self.c

    def penalty_report(self) -> dict:
        """§7.5 classification of every context entry."""
        return {
            "boost": np.where(self.c > 1)[0].tolist(),
            "damped": np.where((self.c > 0) & (self.c < 1))[0].tolist(),
            "removed": np.where(self.c == 0)[0].tolist(),
            "penalty": np.where(self.c < 0)[0].tolist(),
        }


def worked_example():
    """§7.3 — the project's reference numeric example, reproduced exactly.

    Perfume A (citrus/cool), perfume B (woody/warm);
    features = [sillage, longevity];
    A(25C) = [[0.9, 0.3], [0.4, 0.8]]; u = [0.5, 0.9].

    Normal temperature: S = [0.72, 0.92] -> B wins.
    Cold (5C): c_cold = [0.4, 1.2] -> A_cold = [[0.36, 0.36], [0.16, 0.96]],
    S_cold = [0.504, 0.944] -> A collapses, B still wins but now its score
    comes almost entirely from longevity.
    """
    A = np.array([[0.9, 0.3], [0.4, 0.8]])
    u = np.array([0.5, 0.9])
    S_normal = A @ u
    cold = TemperatureOperator(C_COLD).apply_to_matrix(A)
    S_cold = cold @ u
    return {
        "A_base": A,
        "u": u,
        "S_normal": S_normal,           # [0.72, 0.92]
        "A_cold": cold,                 # [[0.36, 0.36], [0.16, 0.96]]
        "S_cold": S_cold,               # [0.504, 0.944]
        "winner_normal": "B",
        "winner_cold": "B",
    }


# ---------------------------------------------------------------------------
# §7.4 revision 2026-11-09 (finding ML-4) — the D2 temperature-model test
# ---------------------------------------------------------------------------

def log_intensity(T, c0=1.0):
    """ℓ(T) = ln c(T) helpers work on any callable c(T); convenience alias."""
    return np.log(c0(T))


def second_difference(ell_values):
    """D2 = ℓ(T+h) − 2ℓ(T) + ℓ(T−h) from three consecutive log-intensities
    [ℓ(T−h), ℓ(T), ℓ(T+h)]."""
    e = np.asarray(ell_values, dtype=float).ravel()
    if e.size != 3:
        raise ValueError("need exactly three log-intensity values [T-h, T, T+h]")
    return float(e[2] - 2.0 * e[1] + e[0])


def arrhenius_second_difference(T: float, h: float, E_over_R: float) -> float:
    """Clausius–Clapeyron/Arrhenius prediction: ℓ ∝ −(E/R)/T gives
    D2 = −(E/R) · 2h² / (T(T²−h²)) ≠ 0 for every T.

    NOTE units: T and h are absolute (Kelvin) here — the 1/T curvature is
    what the formula encodes. Verdicts of `select_temperature_model` are
    unit-safe (the regime classification barely changes under a °C offset),
    but the fitted E_over_R is only meaningful with Kelvin inputs."""
    T, h = float(T), float(h)
    if not (h > 0 and T > h):
        raise ValueError("need T > h > 0")
    return -E_over_R * 2.0 * h * h / (T * (T * T - h * h))


def select_temperature_model(temperatures, log_intensities, noise_floor: float = 0.0):
    """Decide between the three candidate c(T) behaviours at a probe point
    (revision §7.4/ML-4):

    - ``"log-linear"``: D2 ≈ 0 within one branch — the piecewise exponential
      model is consistent (no evidence of curvature or a break at T);
    - ``"arrhenius"``: D2 matches −(E/R)·2h²/(T(T²−h²)) for a plausible
      E/R — smooth curvature, no breakpoint (E/R fit assumes Kelvin T);
    - ``"step-change"``: a discontinuity (|ℓ(T+h) − ℓ(T−h)| large while the
      two half-differences disagree in sign/magnitude) — refutes every
      continuous model (the ~35 °C claim's signature).

    Returns a dict with the measured D2, the best-fitting E/R, and the verdict.
    """
    T = np.asarray(temperatures, dtype=float).ravel()
    ell = np.asarray(log_intensities, dtype=float).ravel()
    if T.size != 3 or not np.allclose(np.diff(T), np.diff(T)[0]):
        raise ValueError("need exactly three equally-spaced temperatures [T-h, T, T+h]")
    h = float(T[1] - T[0])
    d2 = second_difference(ell)
    # best-fitting E/R under the Arrhenius form
    denom = -2.0 * h * h / (T[1] * (T[1] ** 2 - h * h))
    E_over_R = d2 / denom if denom != 0 else np.inf
    # step-change signature: one half-gap near zero while the other is large
    # (a discontinuity), ruling out every continuous model
    half_gaps = [abs(ell[1] - ell[0]), abs(ell[2] - ell[1])]
    floor = max(noise_floor, 1e-12)
    if max(half_gaps) > 10.0 * floor and max(half_gaps) > 5.0 * (min(half_gaps) + floor):
        verdict = "step-change"
    elif abs(d2) <= floor:
        verdict = "log-linear"
    else:
        verdict = "arrhenius"
    return {
        "D2": d2,
        "h": h,
        "E_over_R_fit": float(E_over_R),
        "verdict": verdict,
        "piecewise_breakpoint_signature": "D2 = k·c·h at T = T_ref",
    }
