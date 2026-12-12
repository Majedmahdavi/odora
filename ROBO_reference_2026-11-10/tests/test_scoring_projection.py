"""§3 — S = A V^T, cosine vs euclidean, orthogonal projection."""

import numpy as np
import pytest

from scent_matrix.scoring import score, cosine_similarity, euclidean_distance, rank
from scent_matrix.projection import (
    orthogonal_projection_matrix,
    project_user,
    nearest_achievable,
)


def test_basic_scoring_shape():
    A = np.array([[0.9, 0.2], [0.3, 0.8], [0.5, 0.5]])
    S = score(A, [1.0, 0.0])
    assert S.shape == (3,)
    assert S[0] == pytest.approx(0.9)  # pure-coolness user -> citrus leads


def test_formula_invariant_to_dimension_growth():
    # §3.2 scale rule: more questions only widen A and V; S = A V^T unchanged
    rng = np.random.default_rng(1)
    for m in (2, 5, 50):
        A = rng.random((10, m))
        V = rng.random(m)
        assert score(A, V).shape == (10,)


def test_cosine_sees_ratios_not_magnitude():
    # §3.3: a loud user (10x entries) and a quiet user with the same ratios
    # share taste — cosine identical, euclidean very different.
    u = np.array([1.0, 2.0, 3.0])
    p = np.array([10.0, 20.0, 30.0])
    assert cosine_similarity(u, p) == pytest.approx(1.0)
    assert euclidean_distance(u, p) > 30.0


def test_cosine_orthogonal_zero():
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)


def test_ranking_orders_descending():
    A = np.array([[0.9, 0.2], [0.3, 0.8]])
    r = rank(A, [0.9, 0.1])
    assert r[0][0] == 0  # perfume_1 wins for a coolness-seeker


# -- §3.4 projection -------------------------------------------------------

def test_projection_matrix_idempotent_and_symmetric():
    # mathematical projector: P^2 = P and P = P^T (Axler ch. 5)
    rng = np.random.default_rng(3)
    A = rng.random((6, 3))
    P = orthogonal_projection_matrix(A)
    assert np.allclose(P @ P, P, atol=1e-10)
    assert np.allclose(P, P.T, atol=1e-10)


def test_projection_sympy_paper_check():
    # "digital paper": verify P = A(A^T A)^{-1} A^T satisfies P^2 = P symbolically
    import sympy as sp

    a11, a12, a21, a22 = sp.symbols("a11 a12 a21 a22", nonzero=True)
    A = sp.Matrix([[a11, a12], [a21, a22]])
    P = A * (A.T * A).inv() * A.T
    diff = sp.simplify(P * P - P)
    assert diff == sp.zeros(2, 2)


def test_projection_maps_onto_column_space():
    rng = np.random.default_rng(5)
    A = rng.random((5, 2))
    v = rng.random(5)
    Pv = project_user(v, A)
    # residual is orthogonal to every column of A (shortest distance, §3.4)
    residuals = v - Pv
    assert np.allclose(A.T @ residuals, 0.0, atol=1e-10)


def test_nearest_achievable_pick():
    A = np.array([[0.9, 0.2], [0.3, 0.8]])
    projected, idx, dist = nearest_achievable([0.8, 0.7], A)
    assert 0 <= idx <= 1
    assert dist >= 0
