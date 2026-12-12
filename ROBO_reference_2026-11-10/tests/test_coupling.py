"""§9 — coupling maps, block-diagonal F_total, the grand scheme."""

import numpy as np
import pytest

from scent_matrix.coupling import (
    CouplingMap,
    PhysicalBlock,
    PsychologicalBlock,
    GeneticBlock,
    FTotal,
    grand_scheme,
)


def test_one_way_coupling_reference_example():
    # §9.2: alpha=0.5, [T_env=40, T_body=37] -> [40, 57]
    ex = CouplingMap.reference_example()
    assert np.allclose(ex["y_phys"], [40.0, 57.0])
    assert np.allclose(ex["W_int"], [[1, 0], [0.5, 1]])


def test_two_way_block():
    cm = CouplingMap(alpha=0.5, beta=0.2)
    assert np.allclose(cm.two_way, [[1.0, 0.5], [0.2, 1.0]])
    y = cm(np.array([40.0, 37.0]), two_way=True)
    assert y[0] == pytest.approx(40 + 0.5 * 37)
    assert y[1] == pytest.approx(0.2 * 40 + 37)


def test_ftotal_block_diagonal_structure():
    # §9.3 golden rule: independence between blocks (zeros), correlation inside
    F = FTotal(
        b_phys=PhysicalBlock(0.5, 0.2),
        b_psych=PsychologicalBlock(diag=[1.0, 0.0, 0.5]),
        b_gen=GeneticBlock(diag=[1.0, 0.0]),
    )
    M = F.matrix()
    assert M.shape == (7, 7)
    # zeros outside the diagonal blocks
    assert np.all(M[:2, 2:] == 0)
    assert np.all(M[2:5, :2] == 0) and np.all(M[2:5, 5:] == 0)
    assert np.all(M[5:, :5] == 0)
    # alpha/beta live only inside the physical block
    assert M[0, 1] == 0.5 and M[1, 0] == 0.2
    assert F.block_structure_isolation_check()


def test_ftotal_without_genetics():
    F = FTotal(PhysicalBlock(0.5, 0.5), PsychologicalBlock(diag=[1.0]))
    assert F.matrix().shape == (3, 3)


def test_trauma_never_mixes_with_temperature():
    # §9.3 rule 1: multiplying by F_total, the trauma slot output is
    # untouched by the physical inputs and vice versa
    F = FTotal(PhysicalBlock(0.9, 0.9), PsychologicalBlock(diag=[1.0, 1.0]))
    x = np.array([40.0, 37.0, 0.7, 0.1])
    t = F(x)
    assert t[2] == pytest.approx(0.7)  # unaffected by T_e/T_b magnitude
    assert t[0] == pytest.approx(40 + 0.9 * 37)


def test_grand_scheme_shapes():
    # §9.4: Final Score = L (F_total x); S = A (L F_total x) — A scores the
    # feature-space vector that L produces from the preprocessed context.
    rng = np.random.default_rng(31)
    A = rng.random((6, 4))
    F = FTotal(PhysicalBlock(0.5, 0.3), PsychologicalBlock(diag=[1.0, 0.8, 0.6]))
    L = rng.random((4, 5))
    x = rng.random(5)
    out = grand_scheme(A, F, L, x)
    assert out["t"].shape == (5,)
    assert out["final_score"].shape == (4,)
    assert out["S"].shape == (6,)
    assert np.allclose(out["S"], A @ L @ (F.matrix() @ x))


def test_adding_genetics_only_appends_a_block():
    # §9.5: extensibility — the trauma/temperature computation is unchanged
    F2 = FTotal(PhysicalBlock(0.5, 0.2), PsychologicalBlock(diag=[1.0, 0.0]))
    F3 = FTotal(PhysicalBlock(0.5, 0.2), PsychologicalBlock(diag=[1.0, 0.0]),
                GeneticBlock(diag=[1.0]))
    x2 = np.array([1.0, 1.0, 0.5, 0.5])
    t2 = F2(x2)
    t3 = F3(np.concatenate([x2, [1.0]]))
    assert np.allclose(t2, t3[:4])  # old blocks byte-identical
