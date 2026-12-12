"""§1 — master feature space & §12.2 normalization."""

import numpy as np
import pytest

from scent_matrix.spaces import FeatureSpace, minmax_normalize, denormalize


def test_space_dimension_and_basis():
    fs = FeatureSpace(names=["coolness", "sweetness", "sillage", "longevity"])
    assert fs.dimension == 4
    assert fs.index_of("sillage") == 2


def test_unique_names_required():
    with pytest.raises(ValueError):
        FeatureSpace(names=["a", "a"])


def test_minmax_normalization_rule():
    # §12.2: z = (x - min) / (max - min)
    z = minmax_normalize(37.0, lo=35.0, hi=40.0)
    assert z == pytest.approx(0.4)


def test_body_temp_must_not_crush_trauma_coefficient():
    # §12.2 motivation: 37 (body temp) next to 0.2 (trauma) — after
    # normalization both live in [0, 1] and neither dominates.
    fs = FeatureSpace(names=["T_body", "trauma"], ref_min=np.array([35.0, 0.0]), ref_max=np.array([40.0, 1.0]))
    z = fs.normalize([37.0, 0.2])
    assert z[0] == pytest.approx(0.4)
    assert z[1] == pytest.approx(0.2)
    assert np.all(z >= 0) and np.all(z <= 1)


def test_denormalize_roundtrip():
    fs = FeatureSpace(names=["t"], ref_min=np.array([35.0]), ref_max=np.array([40.0]))
    z = fs.normalize([36.0])
    back = fs.denormalize(z)
    assert back[0] == pytest.approx(36.0)


def test_subspace_extraction():
    fs = FeatureSpace(names=["a", "b", "c", "d"], ref_min=np.zeros(4), ref_max=np.ones(4))
    sub = fs.subspace(["b", "d"])
    assert sub.names == ["b", "d"]
    assert sub.dimension == 2


def test_zero_span_rejected():
    with pytest.raises(ValueError):
        minmax_normalize(1.0, lo=2.0, hi=2.0)
