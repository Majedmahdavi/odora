"""§7 — temperature operator, worked example (§7.3), A(T), penalties."""

import numpy as np
import pytest

from scent_matrix.temperature import (
    TemperatureOperator,
    ExponentialEvaporation,
    worked_example,
    C_HOT,
    C_COLD,
)


def test_reference_worked_example_exact_numbers():
    # §7.3 — the project's reference numeric example
    ex = worked_example()
    # normal temperature 25C: S = [0.72, 0.92]; B wins
    assert ex["S_normal"][0] == pytest.approx(0.72)
    assert ex["S_normal"][1] == pytest.approx(0.92)
    # cold: A_cold = [[0.36, 0.36], [0.16, 0.96]]
    assert np.allclose(ex["A_cold"], [[0.36, 0.36], [0.16, 0.96]])
    # cold scores: A ≈ 0.504 (doc's Vérification note: exact 0.504, text said
    # 0.36; qualitative conclusion identical), B ≈ 0.944 — B still wins
    assert ex["S_cold"][0] == pytest.approx(0.504)
    assert ex["S_cold"][1] == pytest.approx(0.944)
    assert ex["winner_normal"] == "B" and ex["winner_cold"] == "B"


def test_cold_reorders_score_composition():
    # §7.3 note: in the cold, almost all of B's score comes from longevity
    ex = worked_example()
    A_cold, u = ex["A_cold"], ex["u"]
    longevity_share = (A_cold[1, 1] * u[1]) / ex["S_cold"][1]
    assert longevity_share > 0.9


def test_column_scaling_equals_hadamard_broadcast():
    A = np.array([[0.9, 0.3], [0.4, 0.8]])
    op = TemperatureOperator(C_COLD)
    hadamard = A * C_COLD[None, :]
    diag = A @ np.diag(C_COLD)
    assert np.allclose(op.apply_to_matrix(A), hadamard)
    assert np.allclose(hadamard, diag)  # §7.2: two writings, one operator


def test_hot_vector_semantics():
    # §7.2: hot = sillage 1.5x boosted, longevity halved
    assert C_HOT.tolist() == [1.5, 0.5]
    A = np.array([[0.9, 0.3], [0.4, 0.8]])
    A_hot = TemperatureOperator(C_HOT).apply_to_matrix(A)
    assert A_hot[0, 0] == pytest.approx(1.35)
    assert A_hot[0, 1] == pytest.approx(0.15)


def test_penalty_classification():
    # §7.5 rules: >1 boost, <1 damp, =0 remove, <0 penalty (off-note)
    op = TemperatureOperator([1.5, 0.4, 0.0, -0.7])
    rep = op.penalty_report()
    assert rep["boost"] == [0]
    assert rep["damped"] == [1]
    assert rep["removed"] == [2]
    assert rep["penalty"] == [3]


def test_penalty_drives_score_below_zero():
    # an off-note must *punish*, not merely zero (§7.5)
    A = np.array([[0.9, 0.5]])
    op = TemperatureOperator([-1.0, 1.0])
    S = op.apply_to_matrix(A) @ np.array([1.0, 0.5])
    assert S[0] < 0


def test_exponential_evaporation_continuous_AT():
    # §7.4: A(T) is a continuous function of T — cold/hot are two samples
    anchors_T = [5.0, 25.0, 40.0]
    anchors_c = np.array([[0.4, 1.2], [1.0, 1.0], [1.5, 0.5]])
    model = ExponentialEvaporation(anchors_T, anchors_c)
    c25 = model(25.0)
    assert np.allclose(c25, [1.0, 1.0], atol=0.05)
    c5 = model(5.0)
    assert c5[0] < 0.5 and c5[1] > 1.0   # sillage damped, longevity preserved
    c40 = model(40.0)
    assert c40[0] > 1.2 and c40[1] < 0.6  # sillage boosted, longevity weakened
    # continuity: nearby temperatures give nearby scaling
    assert np.allclose(model(25.001), c25, atol=1e-3)


def test_operator_from_evaporation_model():
    anchors_T = [25.0, 40.0]
    anchors_c = np.array([[1.0, 1.0], [1.5, 0.5]])
    model = ExponentialEvaporation(anchors_T, anchors_c)
    op = TemperatureOperator.from_evaporation(model, 40.0)
    A = np.array([[0.9, 0.3]])
    out = op.apply_to_matrix(A)
    assert out[0, 0] > 0.9 and out[0, 1] < 0.3
