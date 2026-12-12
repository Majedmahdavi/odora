"""§4 — SVD, eigen-perfumes, rank-k, collision avoidance, completion."""

import numpy as np
import pytest

from scent_matrix.spectral import SpectralEngine, matrix_completion


def test_svd_reconstruction():
    rng = np.random.default_rng(11)
    A = rng.random((12, 6))
    eng = SpectralEngine(A)
    assert np.allclose(eng.U @ np.diag(eng.s) @ eng.Vt, A, atol=1e-9)


def test_eigen_perfumes_orthonormal():
    # §4.4 rule 1: rows of V^T form an orthonormal basis of the fragrance space
    rng = np.random.default_rng(2)
    eng = SpectralEngine(rng.random((10, 4)))
    V = eng.eigen_perfumes.T
    assert np.allclose(V.T @ V, np.eye(4), atol=1e-9)


def test_covariance_eigenvectors_orthogonal_and_match_sigma_squared():
    # symmetric covariance -> orthogonal eigenvectors; eigenvalues = sigma^2
    rng = np.random.default_rng(4)
    A = rng.random((15, 4))
    eng = SpectralEngine(A)
    w, Q = eng.covariance_eigen()
    assert np.allclose(Q.T @ Q, np.eye(4), atol=1e-8)
    assert np.allclose(np.sqrt(np.clip(w, 0, None)), eng.s, atol=1e-8)


def test_rank_k_is_best_low_rank_approximation():
    # Eckart-Young: the truncated SVD minimizes the Frobenius error among
    # all rank-k matrices — any *other* choice of kept components is worse.
    rng = np.random.default_rng(6)
    A = rng.random((9, 5))
    eng = SpectralEngine(A)
    A2 = eng.rank_k(2)
    # alternative rank-2: keep components 1 and 3 instead of 0 and 1
    alt = eng.U[:, [1, 2]] @ np.diag(eng.s[[1, 2]]) @ eng.Vt[[1, 2], :]
    assert np.linalg.norm(A - A2, "fro") < np.linalg.norm(A - alt, "fro")


def test_rank_k_denoises_contradictory_answers():
    # §4.3: signal lives in strong components; dropping weak components
    # (the noise slots) moves the estimate *toward* the clean signal.
    rng = np.random.default_rng(8)
    clean = rng.random((8, 3)) @ rng.random((3, 6))
    noisy = clean + 0.05 * rng.standard_normal((8, 6))
    eng = SpectralEngine(noisy)
    k = eng.optimal_k(0.98)
    assert k < 6
    assert np.linalg.norm(eng.rank_k(k) - clean) < np.linalg.norm(noisy - clean)


def test_variance_explained_sorted_and_sums_to_one():
    eng = SpectralEngine(np.array([[2.0, 0.0], [0.0, 1.0], [0.0, 0.0]]))
    v = eng.variance_explained()
    assert v.sum() == pytest.approx(1.0)
    assert (np.diff(v) <= 1e-12).all()


def test_collision_detection_identical_perfumes():
    # §4.4 rule 2: two perfumes on the same eigenvector with near eigenvalues
    # are practically one perfume
    A = np.array([
        [0.9, 0.1, 0.0],
        [0.9, 0.1, 0.0],   # identical to row 0
        [0.1, 0.2, 0.8],
    ])
    eng = SpectralEngine(A)
    collisions = eng.detect_collisions(cosine_threshold=0.999)
    assert any(c["perfume_i"] == 0 and c["perfume_j"] == 1 for c in collisions)


def test_matrix_completion_fills_missing():
    # §4.5 / Netflix logic: low-rank matrix with holes is recoverable
    rng = np.random.default_rng(12)
    true = rng.random((8, 3)) @ rng.random((3, 7))
    mask = rng.random(true.shape) < 0.3  # 30% missing
    holed = true.copy()
    holed[mask] = np.nan
    filled = matrix_completion(holed, mask, iterations=200)
    assert np.allclose(filled[~mask], true[~mask])       # known entries untouched
    assert np.linalg.norm(filled[mask] - true[mask]) / np.linalg.norm(true[mask]) < 0.35


def test_collision_strength_band_both_branches():
    # §4.4: two perfumes on the same eigenvector with *near* projection
    # strengths are practically one; very different strengths on the same
    # axis are not flagged as "same band".
    A = np.array([
        [0.9, 0.1, 0.05],
        [0.89, 0.11, 0.06],   # near-identical direction AND strength
        [0.05, 0.9, 0.4],     # different axis
    ])
    eng = SpectralEngine(A)
    cols = eng.detect_collisions(cosine_threshold=0.99)
    same = [c for c in cols if c["perfume_i"] == 0 and c["perfume_j"] == 1]
    assert same and same[0]["same_eigenvalue_band"] is True


def test_collision_band_false_when_strengths_differ():
    # same dominant eigenvector and identical direction, but very different
    # projection magnitudes -> NOT the same eigenvalue band (§4.4 conjunction)
    A = np.array([
        [0.48, 0.48, 0.0],
        [0.97, 0.97, 0.0],   # proportional direction, ~2x strength
    ])
    eng = SpectralEngine(A)
    cols = eng.detect_collisions(cosine_threshold=0.99)
    assert cols and cols[0]["cosine"] > 0.99
    assert cols[0]["same_eigenvalue_band"] is False
