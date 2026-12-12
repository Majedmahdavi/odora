"""§10 — tensor store for discrete contexts; CP/Tucker; policy rule."""

import numpy as np
import pytest

from scent_matrix.tensor_layer import ContextTensor, tensor_policy


def test_policy_continuous_vs_discrete():
    # §10.4: temperature/time -> operator (no matrix per value);
    # occasion/season -> tensor storage legitimate
    assert tensor_policy("temperature") == "operator"
    assert tensor_policy("occasion") == "tensor"
    assert tensor_policy("season") == "tensor"
    with pytest.raises(ValueError):
        tensor_policy("mood")


def test_tensor_from_context_matrices():
    # §10.1: notebook of pages — one A per discrete occasion
    party = np.array([[0.9, 0.2], [0.4, 0.8]])
    work = np.array([[0.5, 0.5], [0.3, 0.7]])
    sport = np.array([[0.8, 0.1], [0.2, 0.4]])
    T = ContextTensor.from_matrices({"party": party, "work": work, "sport": sport})
    assert T.data.shape == (2, 2, 3)
    assert np.allclose(T.slice_for("party"), party)


def test_cp_decomposition_reconstructs_low_rank_tensor():
    rng = np.random.default_rng(9)
    # a rank-2 tensor: exactly recoverable by CP with rank 2
    factors = [rng.random((5, 2)), rng.random((4, 2)), rng.random((3, 2))]
    data = np.einsum("ar,br,cr->abc", *factors)
    T = ContextTensor(data, ["ctx1", "ctx2", "ctx3"])
    assert T.reconstruction_error_cp(rank=2) < 1e-4
    assert T.reconstruction_error_cp(rank=1) > 0.05  # rank 1 is not enough


def test_tucker_decomposition_shapes():
    rng = np.random.default_rng(10)
    data = rng.random((6, 5, 4))
    T = ContextTensor(data, [f"c{i}" for i in range(4)])
    core, factors = T.tucker(ranks=[3, 3, 2])
    assert core.shape == (3, 3, 2)
    assert len(factors) == 3
