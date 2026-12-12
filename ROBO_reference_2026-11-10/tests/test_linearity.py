"""The hypothesis lattice and its statistical tests (paper §6)."""

import numpy as np
import pytest

from scent_matrix.linearity import (
    REFUTATION_MAP,
    MIN_LEVELS_TO_DISTINGUISH_GATING,
    affine_regime_error_bound,
    cone_classification,
    enantiomer_misfit_bound,
    factorial_additivity_test,
    factorial_power,
    projective_residual_test,
)
from scent_matrix.calibration import temperature_identifiability_report


def test_refutation_map_lattice_consistency():
    # refutation is NOT monotone across the lattice (H_mol ⊂ H_proj, yet
    # enantiomers refute H_proj while sparing H_mol) — pin the exact map:
    assert all(isinstance(m["H_grp"], bool) for m in REFUTATION_MAP.values())
    # the two H_proj survivors of interest
    assert REFUTATION_MAP["enantiomer_descriptors_equal_intensity"]["H_mol"] is False
    assert REFUTATION_MAP["pure_masking_direction_inside_cone"]["H_proj"] is False
    assert REFUTATION_MAP["dose_dependent_quality"]["H_proj"] is True
    assert REFUTATION_MAP["emergent_direction_outside_cone"]["H_proj"] is True
    assert REFUTATION_MAP["dose_dependent_intensity"]["H_proj"] is None  # paper's "—"
    assert MIN_LEVELS_TO_DISTINGUISH_GATING == 3


def test_cone_masking_vs_emergent():
    m1, m2 = np.array([1.0, 0.0, 0.2]), np.array([0.0, 1.0, 0.1])
    # pure masking: same direction, lower intensity
    masking = cone_classification(m1, m2, 0.5 * (m1 + m2))
    assert masking["classification"] == "masking"
    # emergent: a third direction appears
    emergent = cone_classification(m1, m2, m1 + m2 + np.array([0.0, 0.0, 5.0]))
    assert emergent["classification"] == "emergent"


def test_enantiomer_misfit_bound_positive_and_zero():
    d = enantiomer_misfit_bound(np.array([1.0, 0.0]), np.array([0.0, 1.0]))
    assert d == pytest.approx(1.0)
    assert enantiomer_misfit_bound(np.array([0.3, 0.2]), np.array([0.3, 0.2])) == 0.0


def test_factorial_power_formula():
    # paper numerics: sigma=0.1, delta=0.1, rho=0, alpha=0.05, power=0.8 → 32
    assert factorial_power(0.1, 0.1) == 32
    assert factorial_power(0.1, 0.1, rho=0.5) == 16
    assert factorial_power(0.2, 0.1) == 126
    with pytest.raises(ValueError):
        factorial_power(0.1, 0.0)


def test_factorial_additivity_test_rejects_interaction():
    rng = np.random.default_rng(21)
    n = 200
    # additive world: means obey m11 - m12 - m21 + m22 = 0
    y11 = 0.5 + 0.1 * rng.standard_normal(n)
    y12 = 0.4 + 0.1 * rng.standard_normal(n)
    y21 = 0.3 + 0.1 * rng.standard_normal(n)
    y22 = 0.2 + 0.1 * rng.standard_normal(n)
    out_add = factorial_additivity_test(y11, y12, y21, y22, sigma=0.1)
    assert not out_add["additivity_rejected"]
    # non-additive world: interaction of +0.2
    y22b = 0.4 + 0.1 * rng.standard_normal(n)
    out_int = factorial_additivity_test(y11, y12, y21, y22b, sigma=0.1)
    assert out_int["additivity_rejected"] and out_int["p_value"] < 0.01


def test_projective_residual_test_detects_emergence():
    rng = np.random.default_rng(22)
    m = 24
    P = np.eye(m)                                      # identity basis
    m1, m2 = rng.random(m), rng.random(m)
    # H_proj-consistent mixture: convex combination + isotropic small noise
    a = 0.3
    m12 = a * m1 + (1 - a) * m2 + 0.001 * rng.standard_normal(m)
    ok = projective_residual_test(P, m1, m2, m12, noise_var=1e-6, n_obs=1)
    assert not ok["H_proj_rejected"]
    # emergent third direction
    m12_bad = a * m1 + (1 - a) * m2 + 0.5 * np.roll(m1, 1)
    bad = projective_residual_test(P, m1, m2, m12_bad, noise_var=1e-6, n_obs=1)
    # corrigendum: df = m - rank(B) = 24 - 2 = 22, and c(a) = 1 + a1^2 + a2^2
    assert bad["H_proj_rejected"] and ok["df"] == 22 and bad["df"] == 22


def test_projective_residual_law_simulation_adjudicated():
    # Monte-Carlo under H_proj: E[stat] = (m-2) * (1 + a1^2 + a2^2)
    # (the corrigendum pin: the OLD c(a) with the (1-a1-a2)^2 term fails this)
    rng = np.random.default_rng(7)
    m, sigma, r, N = 24, 1.0, 30, 1500
    a1, a2 = 0.25, 0.25
    stats = []
    se = sigma / np.sqrt(r)
    for _ in range(N):
        v1, v2 = rng.standard_normal(m), rng.standard_normal(m)
        n1 = v1 + se * rng.standard_normal(m)
        n2 = v2 + se * rng.standard_normal(m)
        n12 = a1 * v1 + a2 * v2 + se * rng.standard_normal(m)
        B = np.column_stack([n1, n2])
        a, *_ = np.linalg.lstsq(B, n12, rcond=None)
        R = n12 - B @ a
        stats.append(r * float(R @ R) / sigma**2 / (1 + a1**2 + a2**2))
    emp = np.mean(stats)
    assert abs(emp - 22.0) < 1.0            # chi2_22 mean; old c(a) would give ~17.9


def test_affine_regime_error_bound():
    assert affine_regime_error_bound(L=2.0, h_norm=0.1) == pytest.approx(0.01)


def test_temperature_identifiability_report():
    cold = temperature_identifiability_report([5.0, 10.0, 15.0], [1.0, 1.0, 1.0])
    assert cold["single_branch_cold_only"] and not cold["synergy_identifiable"]
    const_b = temperature_identifiability_report([10.0, 30.0, 40.0], [1.2, 1.2, 1.2])
    assert const_b["b_constant_only_product_identified"] and not const_b["synergy_identifiable"]
    good = temperature_identifiability_report([10.0, 30.0, 40.0], [0.8, 1.0, 1.3])
    assert good["synergy_identifiable"]
    with pytest.raises(ValueError):
        temperature_identifiability_report([], [])
