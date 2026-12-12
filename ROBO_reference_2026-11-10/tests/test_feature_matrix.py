"""§2 — feature matrix A: construction rules, injectivity constraint."""

import numpy as np
import pytest

from scent_matrix.feature_matrix import FeatureMatrix


def test_semantic_example_2_3():
    # §2.3: three perfumes, two features (coolness, sweetness)
    A = FeatureMatrix(np.array([[0.9, 0.2], [0.3, 0.8], [0.5, 0.5]]),
                      perfume_names=["citrus", "warm_sweet", "balanced"],
                      feature_names=["coolness", "sweetness"])
    assert A.n_perfumes == 3 and A.m_features == 2
    assert A.check_normalized()
    # fingerprint row / distribution column interpretation (§2.2)
    assert A.row(0).tolist() == [0.9, 0.2]
    assert A.column(1).tolist() == [0.2, 0.8, 0.5]


def test_injective_catalog_passes():
    rng = np.random.default_rng(7)
    A = FeatureMatrix(rng.random((30, 5)))
    report = A.check_injectivity()
    assert report["injective"]


def test_linear_dependence_detected():
    # two identical perfumes and a duplicated column -> data team must be
    # asked for more distinguishing features (§2.4 / §4.4)
    A = FeatureMatrix(np.array([
        [0.9, 0.2, 0.4],
        [0.9, 0.2, 0.4],   # duplicate perfume
        [0.1, 0.7, 0.6],
    ]))
    report = A.check_injectivity()
    assert not report["injective"]
    assert report["near_duplicate_rows"]


def test_out_of_range_values_flagged():
    A = FeatureMatrix(np.array([[1.2, 0.3], [0.1, 0.9]]))
    assert not A.check_normalized()


def test_gram_matrix_shape():
    A = FeatureMatrix(np.eye(4))
    assert A.gram().shape == (4, 4)
