"""§6 — direct sum, weighted vector summation, concatenation."""

import numpy as np
import pytest

from scent_matrix.integration import DirectSumSpace, vector_summation, feature_concatenation


def test_direct_sum_dimensions():
    # §6.1: V = V_cross-modal ⊕ V_metabolic ⊕ V_psychological
    ds = DirectSumSpace(["cross_modal", "metabolic", "psychological"], [2, 2, 3])
    assert ds.total_dimension == 7


def test_place_and_extract_roundtrip():
    ds = DirectSumSpace(["sensory", "bio", "psych"], [2, 2, 2])
    placed = ds.place(2, [0.1, 0.9])
    assert placed.tolist() == [0.0, 0.0, 0.0, 0.0, 0.1, 0.9]
    assert ds.extract(2, placed).tolist() == [0.1, 0.9]


def test_block_diagonal_zero_offdiagonal():
    # independence between subspaces is structural: zero blocks (§9.3 rule)
    ds = DirectSumSpace(["phys", "psych"], [2, 3])
    B1 = np.array([[1.0, 0.5], [0.2, 1.0]])
    B2 = np.eye(3) * 0.7
    M = ds.block_diagonal([B1, B2])
    assert M.shape == (5, 5)
    assert np.all(M[:2, 2:] == 0)
    assert np.all(M[2:, :2] == 0)
    assert np.allclose(M[:2, :2], B1)


def test_vector_summation_path_a():
    # §6.2: y_final = w1 yC + w2 yB + w3 yP; each w_i tuned separately
    yC, yB, yP = np.array([1.0, 0.0]), np.array([0.0, 1.0]), np.array([0.5, 0.5])
    out = vector_summation(yC, yB, yP, w1=0.5, w2=0.3, w3=0.2)
    assert out.tolist() == pytest.approx([0.6, 0.4])


def test_concatenation_path_b():
    # §6.3: X_user = [sensory | bio | psych]^T — the ML-preferred route
    x = feature_concatenation([0.1, 0.2], [0.5], [0.9, 0.4, 0.3])
    assert x.tolist() == [0.1, 0.2, 0.5, 0.9, 0.4, 0.3]
