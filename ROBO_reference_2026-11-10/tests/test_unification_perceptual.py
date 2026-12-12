"""The unification obstruction + perceptual basis machinery (paper §2, §5)."""

import numpy as np
import pytest

from scent_matrix.perceptual_basis import (
    PerceptualBasis,
    VirtualCatalog,
    identifiability_report,
    partial_R_identifiability,
    required_molecules,
)
from scent_matrix.unification import (
    BilinearUnification,
    ambiguity_dimension,
    readout_solvability,
)


# -- §2: the unification obstruction -------------------------------------------

def test_degree_obstruction_forces_vanishing():
    from scipy.linalg import null_space

    rng = np.random.default_rng(1)
    # rank-1 AF so that null((AF)^T) ∩ c^perp is non-trivial in R^3
    u, v = rng.random(3), rng.random(4)
    A = np.outer(u, [1.0, 0.0])            # 3 x 2
    F = np.outer([1.0, 0.0], v)            # 2 x 4
    G = rng.random((3, 4))
    c = rng.random(3)
    while abs(np.dot(u, c)) < 0.1:          # keep c off span(u)
        c = rng.random(3)
    uni = BilinearUnification(A, F, c, G)
    # for a generic readout the identity is impossible outright
    assert uni.degree_obstruction(rng.random(3))["identity_possible_only_trivially"] is False
    # a readout in null((AF)^T) ∩ c^perp makes any identity trivially true
    Mat = np.vstack([(A @ F).T, c[None, :]])
    ns = null_space(Mat)
    assert ns.shape[1] >= 1
    assert uni.degree_obstruction(ns[:, 0])["identity_possible_only_trivially"] is True


def test_solvability_with_constant_h0_both_branches():
    rng = np.random.default_rng(2)
    A, F = rng.random((3, 2)), rng.random((2, 4))
    G = rng.random((3, 4))   # k x n so that G^T maps R^k -> R^n
    c = rng.random(3)
    w = rng.random(3)
    # generic w: w^T c != 0 -> unsolvable regardless of range conditions
    out = readout_solvability(A, F, c, G, w, h0=np.ones(3))
    assert out["solvable"] is False and not out["constant_term_vanishes"]

    # CONSTRUCTED solvable instance: A3 = G3, F3 = I  =>  (AF)^T w = G3^T w,
    # automatically in range(G3^T) with y3 = w3; and c3 built orthogonal to w3
    G3 = rng.random((3, 3))
    A3, F3 = G3.copy(), np.eye(3)
    w3 = rng.random(3)
    c3 = rng.random(3)
    c3 = c3 - (c3 @ w3) / (w3 @ w3) * w3        # c3 . w3 = 0 exactly
    out3 = readout_solvability(A3, F3, c3, G3, w3, h0=np.ones(3))
    assert out3["constant_term_vanishes"] and out3["target_in_range_GT"]
    assert out3["solvable"] is True
    # h0 = 0 with a nonzero target: only the trivial branch survives
    out4 = readout_solvability(A3, F3, c3, G3, w3, h0=np.zeros(3))
    assert out4["solvable"] is False


def test_ambiguity_dimension_formula():
    assert ambiguity_dimension(k=4, p=3) == 8
    assert ambiguity_dimension(k=2, p=1) == 0        # p = 1: single point
    assert ambiguity_dimension(k=2, p=3, dim_ker_GT=2) == 6


def test_fusion_is_additive_not_identical():
    rng = np.random.default_rng(3)
    A, F, G = rng.random((3, 2)), rng.random((2, 4)), rng.random((3, 4))
    uni = BilinearUnification(A, F, c=np.zeros(3), G=G, M=rng.random((3, 5)), R=rng.random((5, 4)))
    x = rng.random(4)
    S, E = uni.S(x), uni.E(x)
    assert not np.allclose(S, np.zeros(3)) and abs(E) > 0     # non-degenerate
    assert np.allclose(uni.fusion(x, weight_E=2.0), S + 2.0 * E)
    assert np.allclose(uni.fusion(x, weight_E=0.0), S)        # weight 0 = pure linear form
    assert not np.isclose(float(np.dot(np.ones(3) / 3, S)), E * 3 + 1e-3)  # additive, not identical


# -- §5: perceptual basis --------------------------------------------------------

def _synthetic_molecule_world(rng, n=120, G=5, D=8, m=24, noise=0.0):
    Z = rng.dirichlet(np.ones(G), size=n)             # rows on the simplex
    Q = rng.random((G, D))
    R = rng.random((D, m))
    Y = Z @ Q + noise * rng.standard_normal((n, D))
    return Z, Y, R, Q @ R


def test_P_recovered_exactly_full_rank():
    rng = np.random.default_rng(11)
    Z, Y, R, P_true = _synthetic_molecule_world(rng)
    basis = PerceptualBasis.from_molecule_data(Z, Y, R, normalize=False)
    assert np.allclose(basis.P, P_true, atol=1e-8)


def test_identifiability_rank_failure_raises():
    rng = np.random.default_rng(12)
    Z = rng.dirichlet(np.ones(4), size=60)
    Z = Z[:, :3] @ rng.random((3, 4))                 # rank 3 < G=4
    with pytest.raises(ValueError, match="identifiable"):
        PerceptualBasis.from_molecule_data(Z, rng.random((60, 6)), rng.random((6, 24)))


def test_simplex_closure_linear_after_normalization():
    rng = np.random.default_rng(13)
    Z, Y, R, _ = _synthetic_molecule_world(rng, n=80, G=4)
    basis = PerceptualBasis.from_molecule_data(Z, Y, R)
    assert np.allclose(basis.P.sum(axis=1), 1.0, atol=1e-9)     # P 1 = 1
    x = rng.dirichlet(np.ones(4))
    v = basis.profile(x)
    assert abs(v.sum() - 1.0) < 1e-9 and v.min() >= -1e-12      # closure
    assert basis.closure_residual(x) < 1e-9


def test_validation_bound_scales_with_sigma_min():
    rng = np.random.default_rng(14)
    Z, Y, R, _ = _synthetic_molecule_world(rng, n=60, G=4)
    basis = PerceptualBasis.from_molecule_data(Z, Y, R)
    X1 = rng.random(30) + 0.1
    X2 = rng.random(30) * 0.001
    X_t1 = np.column_stack([np.ones(30), X1])
    X_t2 = np.column_stack([np.ones(30), X2])        # ill-conditioned proxy
    b1 = basis.validation_bound(0.1, 0.0, X_t1)
    b2 = basis.validation_bound(0.1, 0.0, X_t2)
    assert b2 > b1                                    # weaker design → looser bound


def test_required_molecules_formula():
    assert required_molecules(G=24, sigma=0.1, eta=0.05) == 96
    assert required_molecules(G=24, sigma=0.2, eta=0.1) == 96


def test_partial_R_identifiability():
    mask = np.zeros((8, 24))
    mask[:, :10] = 1.0
    out = partial_R_identifiability(mask)
    assert out["identifiable_columns"] == list(range(10))
    assert out["lost_columns"] == list(range(10, 24))


# -- chemistry-first recommendation ----------------------------------------------

def test_recommend_composition_and_anchors():
    rng = np.random.default_rng(15)
    Z, Y, R, _ = _synthetic_molecule_world(rng, n=60, G=5)
    basis = PerceptualBasis.from_molecule_data(Z, Y, R)
    catalog = rng.dirichlet(np.ones(24), size=50)
    vc = VirtualCatalog(basis, catalog_A=catalog,
                        catalog_names=[f"anchor_{i}" for i in range(50)])
    need = basis.P[2]                                  # want exactly group 3's profile
    x, profile = vc.recommend_composition(need)
    assert abs(x.sum() - 1.0) < 1e-6 and x.min() >= -1e-9
    assert float(need @ profile) >= float(need @ basis.P.mean(axis=0)) - 1e-9
    anchors = vc.nearest_catalog_anchors(profile, top=3)
    assert len(anchors) == 3 and all(-1 <= a["cosine"] <= 1 for a in anchors)
    assert anchors[0]["cosine"] >= anchors[1]["cosine"]


def test_allergen_group_caps_constrain_recommendation():
    rng = np.random.default_rng(16)
    Z, Y, R, _ = _synthetic_molecule_world(rng, n=60, G=4)
    basis = PerceptualBasis.from_molecule_data(Z, Y, R)
    caps = VirtualCatalog.conservative_group_caps({0: 0, 1: 3}, limits=np.array([0.1, 0.5]))
    assert caps[0] == 0.1 and caps[3] == 0.5
    vc = VirtualCatalog(basis)
    need = basis.P[0]                                  # would love group 1...
    x, _ = vc.recommend_composition(need, allergen_caps={0: 0.1})
    assert x[0] <= 0.1 + 1e-6                         # ...but the cap holds


def test_allergen_constraints_exact_form_B_equals_CH():
    # exact group form exists iff B = C H (paper Thm 5.4): construct it and
    # verify the pushed constraint reproduces molecule-level content exactly
    rng = np.random.default_rng(31)
    H = rng.random((3, 8))          # 3 groups, 8 molecules (x = H w)
    C = rng.random((2, 3))          # 2 allergens spanning groups
    B = C @ H                       # exact by construction
    limits = np.array([0.2, 0.1])
    M, bnd, meta = VirtualCatalog.allergen_constraints(H, B, limits, delta=1.0)
    assert meta["exact"] is True
    w = rng.random(8); w /= w.sum()
    x = H @ w                       # group coordinates of the composition
    assert np.allclose(M @ x, B @ w, atol=1e-8)   # content(Cx) == content(Bw)
    # a generic B outside the row-space form is reported non-exact
    B_gen = rng.random((2, 8))
    _, _, meta_gen = VirtualCatalog.allergen_constraints(H, B_gen, limits)
    assert meta_gen["exact"] is False
    # single-molecule allergen inside a group: conservative cap
    caps = VirtualCatalog.conservative_group_caps({0: 2}, limits=np.array([0.05]))
    assert caps == {2: 0.05}
