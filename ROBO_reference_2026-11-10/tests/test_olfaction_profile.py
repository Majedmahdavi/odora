"""Real-data olfaction layer + user profile (Pyrfume → P; questionnaire → u)."""

import os

import numpy as np
import pytest

from scent_matrix.olfaction import (
    ACCORDS,
    DESCRIPTOR_TO_ACCORD,
    FUNCTIONAL_GROUPS_SMARTS,
    build_R_from_lexicon,
    compute_group_membership,
    fit_perceptual_basis_from_pyrfume,
    validate_on_dream,
)
from scent_matrix.perceptual_basis import PerceptualBasis
from scent_matrix.profile import (
    MOOD_CONCEPTS,
    UserProfile,
    apply_reliability_gates,
    build_need_vector,
)
import scent_matrix.psychometrics as psy

PYRFUME = os.path.join(os.path.dirname(__file__), "..", "data", "external", "pyrfume")


@pytest.fixture(scope="module")
def fitted():
    return fit_perceptual_basis_from_pyrfume(PYRFUME)


# -- group fingerprints --------------------------------------------------------

def test_group_membership_on_known_molecules():
    Z, groups, bad = compute_group_membership([
        "CCOC(C)OCC",        # acetal: ether + alkane chain
        "O=Cc1ccccc1",       # benzaldehyde: aldehyde + aromatic ring
        "CC(=O)OCC",         # ethyl acetate: ester
        "c1ccncc1",          # pyridine: aromatic ring + aromatic N
        "not-a-smiles",      # parse failure
    ])
    assert bad == [4]
    col = {name: j for j, name in enumerate(groups)}
    assert Z[0, col["ether"]] == 1 and Z[0, col["ester"]] == 0
    assert Z[1, col["aldehyde"]] == 1 and Z[1, col["aromatic_ring"]] == 1
    assert Z[2, col["ester"]] == 1 and Z[2, col["ketone"]] == 0   # disjointness fix
    assert Z[3, col["aromatic_N"]] == 1


def test_lexicon_maps_to_engine_accords():
    R, info = build_R_from_lexicon(list(DESCRIPTOR_TO_ACCORD)[:50])
    assert R.shape[1] == 24
    assert info["n_mapped"] == 50
    # every mapped accord is a real engine column
    assert all(a in ACCORDS for a in DESCRIPTOR_TO_ACCORD.values())
    # DREAM vocabulary is covered where we claim it
    for d in ["Fruit", "Burnt", "Spices", "Musky", "Sweet"]:
        assert d.lower() in DESCRIPTOR_TO_ACCORD


# -- the real fit ----------------------------------------------------------------

def test_real_basis_identifiable_and_closed(fitted):
    basis, rep = fitted
    assert rep["n_molecules"] == 3523
    assert rep["identifiability"]["full_rank"] is True
    assert np.allclose(basis.P.sum(axis=1), 1.0, atol=1e-9)   # simplex closure
    assert np.all(basis.P >= -1e-12)                          # NNLS non-negativity
    assert len(rep["covered_accords"]) >= 18                  # real coverage
    # the pruned dependent groups are reported, never silent
    assert isinstance(rep["dropped_dependent_groups"], list)


def test_dream_validation_positive_signal(fitted):
    basis, rep = fitted
    res = validate_on_dream(basis, PYRFUME, fit_groups=rep["groups"])
    rs = [v["pearson_r"] for v in res.values()]
    assert len(res) >= 14
    assert np.mean(rs) > 0.05                                  # real cross-dataset signal
    assert res["Fruit"]["pearson_r"] > 0.25                    # strongest family
    assert all(v["n"] >= 400 for v in res.values())            # DREAM n=480 per descriptor


def test_nnls_matches_ols_when_ols_is_nonnegative():
    rng = np.random.default_rng(5)
    Z = rng.dirichlet(np.ones(4), 60)
    Q = rng.random((4, 5))
    Y = Z @ Q                                                  # noiseless, OLS exact
    R = np.eye(5)
    ols = PerceptualBasis.from_molecule_data(Z, Y, R, normalize=False, method="ols")
    nnls = PerceptualBasis.from_molecule_data(Z, Y, R, normalize=False, method="nnls")
    assert np.allclose(ols.P, nnls.P, atol=1e-6)
    with pytest.raises(ValueError):
        PerceptualBasis.from_molecule_data(Z, Y, R, method="bogus")


# -- profile ------------------------------------------------------------------------

def test_need_vector_shape_and_mood_shift():
    feats = list(ACCORDS)
    M_S = np.zeros((24, 2))
    M_S[feats.index("sweet"), 0] = 1.0        # pitch -> sweet prior
    u0 = build_need_vector(feats, M_S, 1.0, 0.0, mood=None)
    u1 = build_need_vector(feats, M_S, 1.0, 0.0, mood="calm")
    # calm shift raises sweet(0.4) + powdery(0.8) per §12.4
    assert u1[feats.index("powdery")] == pytest.approx(0.5 * 0.8)
    assert u1[feats.index("sweet")] > u0[feats.index("sweet")] - 1e-9
    assert np.all((u1 >= 0) & (u1 <= 1))
    with pytest.raises(ValueError):
        build_need_vector(feats, M_S, 0.5, 0.5, mood="happy")


def test_user_profile_roundtrip():
    up = UserProfile(frequency=0.7, color_hue=0.2, mood="energy", body_type=1.2)
    M_S = np.zeros((24, 2))
    u = up.need_vector(ACCORDS, M_S)
    assert u.shape == (24,) and np.all((u >= 0) & (u <= 1))
    ctx = up.to_context(T_env=30.0)
    assert 0 <= ctx.T_env <= 1                                # normalized
    assert MOOD_CONCEPTS == ("calm", "energy")


def test_reliability_gates():
    rng = np.random.default_rng(7)
    true_items = rng.random(12)                       # item effects
    subj = rng.random(40)                             # subject effects (alpha needs them)
    t1 = true_items[:, None] + subj[None, :] + 0.03 * rng.standard_normal((12, 40))
    t2 = t1 + 0.02 * rng.standard_normal(t1.shape)
    out = apply_reliability_gates(t1, test_retest=t2)
    assert out["alpha"] > 0.9 and out["alpha_gate"] is True
    assert out["icc"] > 0.7 and out["icc_gate"] is True
    # degenerate data: undefined -> None gates
    deg = apply_reliability_gates(np.ones((3, 5)))
    assert deg["alpha_gate"] in (False, None)


def test_cronbach_alpha_edge_cases():
    assert psy.cronbach_alpha(np.ones((2, 4))) is None        # zero variance
    assert psy.cronbach_alpha(np.array([[1.0]])) is None      # single item
