"""§5 — cross-modal mapping, embeddings, prior, kernel analysis."""

import numpy as np
import pytest

from scent_matrix.cross_modal import (
    CrossModalMap,
    SensoryEmbedding,
    MetabolicEmbedding,
    PriorWeight,
    kernel_cross_modal_map,
)


def test_linear_map_applies():
    L = np.array([[0.5, 0.2], [0.1, 0.9], [0.3, 0.3]])
    cm = CrossModalMap(L)
    y = cm([1.0, 0.0])
    assert y.shape == (3,)
    assert y[0] == pytest.approx(0.5)


def test_sensory_embedding_ms_shape():
    # §5.3: M_S is N x 2 — column 1 = frequency effect, column 2 = color
    N = 5
    M_S = np.zeros((N, 2))
    M_S[:, 0] = 0.6   # frequency weights
    M_S[:, 1] = 0.3   # color weights
    emb = SensoryEmbedding(M_S)
    v = emb(f=1.0, c=0.5)
    assert v.shape == (N,)
    assert v[0] == pytest.approx(0.6 * 1.0 + 0.3 * 0.5)


def test_embedding_matrix_shape_enforced():
    with pytest.raises(ValueError):
        SensoryEmbedding(np.zeros((4, 3)))


def test_metabolic_embedding_and_prior():
    M_B = np.array([[0.2, 0.0], [0.0, 0.8], [0.5, 0.1]])
    mb = MetabolicEmbedding(M_B, ["skin_ph", "diet"])
    v = mb([0.4, 0.9])
    assert v.shape == (3,)
    # §5.4: prior W bends the search space instead of filtering
    W = np.diag([1.0, 1.2, 0.8])
    prior = PriorWeight(W)
    bent = prior(v)
    assert bent[1] == pytest.approx(v[1] * 1.2)


def test_noninjective_kernel_is_ambiguity_region():
    # §5.5: L with a non-trivial kernel maps distinct profiles to one output
    L = np.array([[1.0, 2.0], [2.0, 4.0]])  # rank 1, ker = span([2, -1])
    cm = CrossModalMap(L)
    d = cm.diagnose()
    assert not d["injective"]
    assert d["ambiguity_dimension"] == 1
    k = d["kernel_basis"].ravel()
    assert np.allclose(L @ k, 0.0, atol=1e-10)


def test_surjective_but_not_injective_allowed():
    # §5.5 design case: L is surjective (full rank onto R^2) but NOT
    # injective — distinct sensory profiles collide into one output; that
    # is sanctioned, and the ambiguity dimension measures the cost.
    L = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])  # 2x3, rank 2, ker = span(e3)
    cm = CrossModalMap(L)
    d = cm.diagnose()
    assert d["surjective"]
    assert not d["injective"]
    assert d["ambiguity_dimension"] == 1
    # two profiles differing only in the kernel direction map to the same y
    x1, x2 = np.array([0.3, 0.7, 0.0]), np.array([0.3, 0.7, 5.0])
    assert np.allclose(cm(x1), cm(x2))


def test_kernelized_map_beats_linear_on_nonlinear_data():
    # §5.2: when y = Lx fails (nonlinear relation), the RBF/Hilbert-space map
    # recovers the relation while the linear fit cannot.
    rng = np.random.default_rng(21)
    X = rng.uniform(-1, 1, size=(60, 1))
    Y = np.hstack([np.sin(3 * X), X**2])          # strongly nonlinear
    # linear least squares
    L_lin = np.linalg.lstsq(X, Y, rcond=None)[0]
    fitted = CrossModalMap.kernelized(L_lin, X, Y, gamma=2.0, lam=1e-4)
    x_test = np.array([[0.3]])
    pred_lin = x_test @ L_lin
    pred_ker = kernel_cross_modal_map(fitted, x_test[0])
    truth = np.array([np.sin(3 * 0.3), 0.3**2])
    assert np.linalg.norm(pred_ker - truth) < np.linalg.norm(pred_lin[0] - truth)
