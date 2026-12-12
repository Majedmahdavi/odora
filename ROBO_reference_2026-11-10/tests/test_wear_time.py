"""Wear-duration extension — physics consistency and behavior."""

import numpy as np
import pytest

from scent_matrix.wear_time import (
    PYRAMID_ANCHOR_HOURS,
    DurationAwareEvaporation,
    window_average_multiplier,
)


def test_window_average_multiplier_bounds():
    # m ∈ (0, 1]; instant window (H→0) → 1; long window → τ/H → 0
    tau = np.array([2.0, 6.0, 12.0])
    assert np.allclose(window_average_multiplier(tau, 0.0), 1.0)
    m2 = window_average_multiplier(tau, 2.0)
    assert np.all((m2 > 0) & (m2 <= 1))
    assert (m2[2] > m2[1]) & (m2[1] > m2[0])          # base outlives heart outlives top
    assert np.all(window_average_multiplier(tau, 1e6) < 1e-4)


def test_exact_value_at_anchor():
    # top note, H = τ = 2h: mean of e^{-t/2} over [0,2] = (1 − e^{−1})/1 ≈ 0.632
    m = window_average_multiplier(np.array([2.0]), 2.0)
    assert m[0] == pytest.approx(1.0 - np.exp(-1.0))


def test_heat_shortens_lifetime_cold_extends():
    features = ["citrus", "floral", "woody"]           # top / heart / base
    base_c = lambda T: np.exp(-6300.0 * (1.0 / (T + 273.15) - 1.0 / 298.15)) * np.ones(3)
    cold = DurationAwareEvaporation(base_c, features, hours=2.0)(5.0)
    ref = DurationAwareEvaporation(base_c, features, hours=2.0)(25.0)
    hot = DurationAwareEvaporation(base_c, features, hours=2.0)(40.0)
    # decay multiplier part (m) shrinks with heat: eff = c*m; compare m alone
    m_cold, m_ref, m_hot = [eff / base_c(T) for eff, T in ((cold, 5.0), (ref, 25.0), (hot, 40.0))]
    assert np.all(m_cold > m_ref) and np.all(m_ref > m_hot)


def test_duration_model_composes_with_chain(data_dir=None):
    # drop-in for OperatorChain: same callable interface, values ⊙-composable
    from scent_matrix.data_io import load_evaporation_physics
    import os

    data = os.path.join(os.path.dirname(__file__), "..", "data")
    space_features = ["citrus", "woody", "vanillic"]
    model, _, _ = load_evaporation_physics(data, space_features)
    aware = DurationAwareEvaporation(model, space_features, hours=2.0)
    instant = aware.hours
    c = np.asarray(model(25.0))
    eff2h = aware(25.0)
    assert np.all(eff2h <= c)                          # decay only reduces
    aware0 = DurationAwareEvaporation(model, space_features, hours=0.0)
    assert np.allclose(aware0(25.0), c)                # H=0 → pure temperature operator
    # base features (12h anchor) retain more than top (2h) over the window
    assert eff2h[space_features.index("vanillic")] > eff2h[space_features.index("citrus")]


def test_pyramid_anchors_documented():
    assert PYRAMID_ANCHOR_HOURS == {"top": 2.0, "heart": 6.0, "base": 12.0}
