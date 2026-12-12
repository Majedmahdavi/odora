"""§11 — chemistry-biology coupling: E = f^T M h, hormone bridge, groups."""

import numpy as np
import pytest

from scent_matrix.chembio import (
    Formulation,
    BiologicalState,
    AffinityMatrix,
    HormoneBridge,
    aggregate_to_functional_groups,
    MOLECULE_GROUP_MAP,
    FUNCTIONAL_GROUPS,
)


def test_bilinear_form():
    # §11.3: E = f^T M h
    f = np.array([0.6, 0.3, 0.1])          # linalool, vanillin, limonene
    M = np.array([[0.8, 0.2, 0.5], [0.1, 0.9, 0.3], [0.4, 0.4, 0.2]])
    h = np.array([1.0, 0.5, 0.7])          # cortisol, pH, sebum
    aff = AffinityMatrix(M)
    assert aff.score(f, h) == pytest.approx(float(f @ M @ h))


def test_formulation_normalization():
    F = Formulation([2.0, 1.0, 1.0], ["linalool", "vanillin", "limonene"])
    z = F.normalized()
    assert z.sum() == pytest.approx(1.0)


def test_hormone_bridge_delta():
    # §11.4: Delta h = T Psi — chronic trauma raises baseline cortisol
    T = np.array([[0.8, 0.0], [0.0, 0.05], [0.2, 0.0]])  # bio x psych
    bridge = HormoneBridge(T)
    delta = bridge.delta_h([1.0, 0.4])
    assert delta[0] == pytest.approx(0.8)   # cortisol up
    h = BiologicalState([0.5, 0.6, 0.7]).with_delta(delta)
    assert h.h[0] == pytest.approx(1.3)


def test_three_layer_operator_flow():
    # part 2 §5 / §11.7: layer1 -> h; layer2 filter; layer3 E = f^T M h
    bridge = HormoneBridge(np.array([[0.8], [0.0], [0.1]]))
    h = BiologicalState([0.5, 0.6, 0.7]).with_delta(bridge.delta_h([1.0]))
    M = AffinityMatrix(np.array([[0.8, 0.2, 0.5], [0.1, 0.9, 0.3]]))
    perfumes = np.array([[0.6, 0.3], [0.2, 0.7]])
    E = np.array([M.score(f, h.h) for f in perfumes])
    assert E.shape == (2,)
    assert not np.allclose(E[0], E[1])


def test_functional_group_aggregation_rank_reduction():
    # §11.5: collapse molecules to functional groups — the "curse of
    # dimensionality" guard; "we work with building structures"
    molecules = ["linalool", "geraniol", "vanillin", "limonene", "ionone"]
    F_mol = np.array([
        [0.5, 0.3, 0.1, 0.2, 0.05],
        [0.1, 0.0, 0.6, 0.4, 0.1],
    ])
    F_grp, groups = aggregate_to_functional_groups(F_mol, molecules)
    assert len(groups) < len(molecules)
    assert F_grp.shape == (2, len(groups))
    # linalool + geraniol summed into the terpene alcohol group
    idx = groups.index("terpene_alcohol")
    assert F_grp[0, idx] == pytest.approx(0.8)


def test_taxonomy_covers_reference_molecules():
    for m in ["linalool", "vanillin", "geraniol", "limonene"]:
        assert m in MOLECULE_GROUP_MAP
        assert MOLECULE_GROUP_MAP[m] in FUNCTIONAL_GROUPS


def test_unknown_molecule_rejected():
    with pytest.raises(KeyError):
        aggregate_to_functional_groups(np.zeros((1, 1)), ["unknown_mol"])
