"""§17 + §14 step 13 — cost function and ML gradient-descent calibration."""

import numpy as np
import pytest

from scent_matrix.cost import WeightedEuclideanCost
from scent_matrix.calibration import GradientDescentCalibrator, ParameterBundle


def test_weighted_distance_zero_when_equal():
    cost = WeightedEuclideanCost([1.0, 2.0, 0.5])
    assert cost.distance([0.2, 0.3, 0.4], [0.2, 0.3, 0.4]) == pytest.approx(0.0)


def test_weighted_distance_weights_features():
    cost = WeightedEuclideanCost([1.0, 10.0])
    d = cost.distance([0.0, 0.0], [0.1, 0.1])
    assert d == pytest.approx(np.sqrt(0.01 + 10 * 0.01))


def test_loss_with_regularization():
    cost = WeightedEuclideanCost([1.0], lam=0.5)
    W = np.array([2.0])
    loss = cost.loss([0.5], [0.4], model_weights=[W])
    assert loss == pytest.approx(0.01 + 0.5 * 4.0)


def test_negative_weights_rejected():
    with pytest.raises(ValueError):
        WeightedEuclideanCost([-1.0])


def test_gd_recovers_true_alpha():
    # the skeleton has a free coupling coefficient alpha; synthetic users
    # were generated with alpha* = 0.6; GD must land close to it.
    rng = np.random.default_rng(17)
    alpha_true = 0.6
    X = rng.random((40, 2))
    Y = X @ np.array([[1.0, 0.0], [alpha_true, 1.0]])  # W_int(alpha*) applied

    def objective(theta):
        alpha = theta[0]
        pred = X @ np.array([[1.0, 0.0], [alpha, 1.0]])
        return float(np.sum((pred - Y) ** 2))

    cal = GradientDescentCalibrator(objective, lr=0.05, max_steps=200)
    out = cal.fit(np.array([0.1]))
    assert abs(out["theta"][0] - alpha_true) < 0.05
    assert out["history"][-1] < out["history"][0]


def test_gd_tunes_subsystem_weights():
    # y_final = w1 yC + w2 yB + w3 yP calibrated against realized satisfaction
    rng = np.random.default_rng(23)
    yC, yB, yP = rng.random((30, 3)), rng.random((30, 3)), rng.random((30, 3))
    w_true = np.array([0.7, 0.2, 0.1])
    realized = w_true[0] * yC + w_true[1] * yB + w_true[2] * yP

    def objective(theta):
        w = np.abs(theta)  # weights are non-negative
        pred = w[0] * yC + w[1] * yB + w[2] * yP
        return float(np.sum((pred - realized) ** 2)) / len(realized)  # mean-scaled for stable GD

    cal = GradientDescentCalibrator(objective, lr=0.05, max_steps=500)
    out = cal.fit(np.array([0.4, 0.3, 0.3]))
    w_hat = np.abs(out["theta"])
    assert np.allclose(w_hat, w_true, atol=0.05)


def test_parameter_bundle():
    pb = ParameterBundle.build(alpha=0.5, beta=0.2)
    assert pb.as_dict() == {"alpha": 0.5, "beta": 0.2}
