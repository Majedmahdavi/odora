"""Wear-duration (مدت پوشیدن) — the time extension of the evaporation operator.

The architecture names *time* only as a third-axis context candidate (§10.2:
day/night, season — discrete, tensor-storable) and models temperature through
evaporation functions (§7.4: the entries of A are functions).  Wear-duration
is NOT explicitly modeled in the document; this module is its principled
extension using the SAME physics already calibrated from PubChem:

    I_j(τ) = exp(−τ / τ_j(T)),        τ_j(T) = anchor_j / c_j(T)

- c_j(T) = P_j(T)/P_j(25°C) is the Clausius–Clapeyron vapor-pressure ratio
  (heat ⇒ higher vapor pressure ⇒ faster evaporation ⇒ shorter lifetime);
- anchor_j is the note-class lifetime at 25°C from the classic perfumery
  pyramid (top ≈ 2 h, heart ≈ 6 h, base ≈ 12 h) — a documented heuristic
  anchor, replaceable when evaporation time-course data arrives (DS-B3/B4);
- for an outing of H hours the perceived intensity is averaged over the
  window:  m_j(T, H) = τ_j(T)·(1 − e^{−H/τ_j(T)}) / H  ∈ (0, 1].

The duration-aware catalog operator is then  A_eff(T, H) = A ⊙ c(T) ⊙ m(T, H),
realized as a composed evaporation callable handed to the OperatorChain —
no engine changes needed (the chain already accepts any T → c(T) callable).
"""

from __future__ import annotations

import numpy as np

from .data_io import ACCORD_NOTE_CLASS

__all__ = ["PYRAMID_ANCHOR_HOURS", "window_average_multiplier", "DurationAwareEvaporation"]

# classic perfumery pyramid at 25 C — heuristic anchor, flagged in docs
PYRAMID_ANCHOR_HOURS = {"top": 2.0, "heart": 6.0, "base": 12.0}


def window_average_multiplier(tau: np.ndarray, hours: float) -> np.ndarray:
    """m = τ(1 − e^{−H/τ})/H — the mean of e^{−t/τ} over t ∈ [0, H]."""
    tau = np.asarray(tau, dtype=float)
    H = float(hours)
    if H <= 0:
        return np.ones_like(tau)  # instant perception: no decay
    return tau * (1.0 - np.exp(-H / tau)) / H


class DurationAwareEvaporation:
    """Compose a base evaporation model c(T) with wear-duration decay.

    Callable interface T → c(T)·m(T, hours) — drop-in for
    ``OperatorChain(evaporation=...)``.
    """

    def __init__(self, base_model, feature_names: list[str],
                 anchors: dict | None = None, hours: float = 0.0):
        self.base = base_model
        self.feature_names = list(feature_names)
        self.anchors = dict(PYRAMID_ANCHOR_HOURS if anchors is None else anchors)
        self.hours = float(hours)
        self.tau_at_ref = np.array(
            [self.anchors[ACCORD_NOTE_CLASS.get(f, "heart")] for f in self.feature_names]
        )

    def __call__(self, T: float) -> np.ndarray:
        c = np.asarray(self.base(T), dtype=float).ravel()
        # τ_j(T) = anchor_j / c_j(T): heat (c>1) shortens the lifetime
        tau = self.tau_at_ref / c
        return c * window_average_multiplier(tau, self.hours)
