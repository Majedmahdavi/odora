"""§11 — The chemistry-biology coupling: formulation vectors, biological
state, the affinity matrix and the bilinear form E = f^T M h.

§11.1 each perfume j is a VOC concentration vector f_j (linalool,
vanillin, geraniol, ...); §11.2 the user's biological state h_user =
[cortisol, skin pH, sebum, ...]; §11.3 the affinity matrix M (k x p)
carries QSPR knowledge and the match score is the bilinear form
E = f^T M h — the mechanistic rival/complement of cosine similarity;
§11.4 the psychological bridge Delta h = T Psi (trauma -> HPA axis ->
baseline cortisol) glues the psychological subspace into the biological
one; §11.5 functional groups instead of single molecules = rank reduction
against the curse of dimensionality; §11.6 mechanistic model (Buck & Axel
olfactory receptors); §11.7 the three-layer operator with its latent
space (manifold learning learns the translator between chemistry and
psychology).
"""

from __future__ import annotations

import numpy as np

__all__ = [
    "Formulation",
    "BiologicalState",
    "AffinityMatrix",
    "HormoneBridge",
    "FUNCTIONAL_GROUPS",
    "MOLECULE_GROUP_MAP",
    "aggregate_to_functional_groups",
]


class Formulation:
    """§11.1 — f_j = [c_1, ..., c_k]^T: concentrations of the odorous VOCs."""

    def __init__(self, concentrations, molecule_names: list[str] | None = None):
        self.c = np.asarray(concentrations, dtype=float).ravel()
        self.molecule_names = molecule_names or [f"molecule_{i + 1}" for i in range(self.c.size)]

    def normalized(self) -> np.ndarray:
        """Scale-free composition profile (sums to 1) — ratios are what the
        bilinear form should compare across price points."""
        total = self.c.sum()
        if total <= 0:
            raise ValueError("formulation concentrations must be positive")
        return self.c / total


class BiologicalState:
    """§11.2 — h_user = [H_cortisol, H_ph, H_sebum, ...]^T."""

    def __init__(self, values, names: list[str] | None = None):
        self.h = np.asarray(values, dtype=float).ravel()
        self.names = names or [f"bio_{i + 1}" for i in range(self.h.size)]

    def with_delta(self, delta_h) -> "BiologicalState":
        """Apply Delta h (e.g. from the trauma->hormone bridge)."""
        d = np.asarray(delta_h, dtype=float).ravel()
        if d.size != self.h.size:
            raise ValueError("delta dimension mismatch")
        return BiologicalState(self.h + d, self.names)


class AffinityMatrix:
    """§11.3 — M in R^{k x p}: QSPR knowledge of molecule x biology
    interaction; entry m_in = stability/pleasantness of molecule i in the
    presence of biological parameter n."""

    def __init__(self, M: np.ndarray, molecule_names=None, bio_names=None):
        self.M = np.asarray(M, dtype=float)
        if self.M.ndim != 2:
            raise ValueError("affinity matrix must be 2-D (molecules x biology)")
        self.molecule_names = molecule_names
        self.bio_names = bio_names

    def score(self, f, h) -> float:
        """E = f^T M h — the bilinear match of formulation with body."""
        f = np.asarray(f, dtype=float).ravel()
        h = np.asarray(h, dtype=float).ravel()
        if f.size != self.M.shape[0] or h.size != self.M.shape[1]:
            raise ValueError("dimension mismatch for the bilinear form")
        return float(f @ self.M @ h)


class HormoneBridge:
    """§11.4 — Delta h = T Psi: the psychological bridge.

    Chronic trauma encodes as stable endocrine change (HPA axis -> baseline
    cortisol); the transform matrix T maps psychological states into
    hormonal deltas that enter h_user and hence E = f^T M h.
    """

    def __init__(self, T: np.ndarray, psych_names=None, bio_names=None):
        self.T = np.asarray(T, dtype=float)
        if self.T.ndim != 2:
            raise ValueError("hormone bridge must be a 2-D matrix (biology x psychology)")
        self.psych_names = psych_names
        self.bio_names = bio_names

    def delta_h(self, Psi) -> np.ndarray:
        psi = np.asarray(Psi, dtype=float).ravel()
        if psi.size != self.T.shape[1]:
            raise ValueError("psychology vector dimension mismatch")
        return self.T @ psi


# §11.5 — functional groups instead of single molecules (curse of
# dimensionality -> rank reduction; "we work with building structures").
FUNCTIONAL_GROUPS = [
    "terpene_alcohol",      # linalool, geraniol
    "aromatic_aldehyde",    # vanillin, benzaldehyde
    "terpene_hydrocarbon",  # limonene, pinene
    "ester",                # linalyl acetate, benzyl acetate
    "ketone",               # ionones, muscone
]

MOLECULE_GROUP_MAP = {
    "linalool": "terpene_alcohol",
    "geraniol": "terpene_alcohol",
    "vanillin": "aromatic_aldehyde",
    "benzaldehyde": "aromatic_aldehyde",
    "limonene": "terpene_hydrocarbon",
    "pinene": "terpene_hydrocarbon",
    "linalyl_acetate": "ester",
    "benzyl_acetate": "ester",
    "ionone": "ketone",
    "muscone": "ketone",
}


def aggregate_to_functional_groups(F_molecules: np.ndarray, molecule_names: list[str]) -> tuple[np.ndarray, list[str]]:
    """§11.5 — collapse the molecule-level matrix (n x k molecules) to the
    functional-group level (n x |groups|): rank reduction, clearer clusters,
    less noise; the ML then works on principal trends, not minor molecules."""
    F_molecules = np.asarray(F_molecules, dtype=float)
    if F_molecules.shape[1] != len(molecule_names):
        raise ValueError("molecule names must align with columns")
    groups_present = []
    for name in molecule_names:
        g = MOLECULE_GROUP_MAP.get(name)
        if g is None:
            raise KeyError(f"molecule {name!r} not in the functional-group taxonomy")
        if g not in groups_present:
            groups_present.append(g)
    out = np.zeros((F_molecules.shape[0], len(groups_present)))
    for j, name in enumerate(molecule_names):
        g = groups_present.index(MOLECULE_GROUP_MAP[name])
        out[:, g] += F_molecules[:, j]
    return out, groups_present


# ---------------------------------------------------------------------------
# §14 step-13 revision 2026-11-09 (findings RY-17/ML-3) — how much data
# identifies M (and what cannot be calibrated at all)
# ---------------------------------------------------------------------------

def identifiability_requirements(k: int, p: int) -> dict:
    """Minimum observations that make M ∈ R^{k×p} uniquely recoverable.

    - vector readouts y_i = M h_i:  unique ⟺ rank[h_1..h_r] = p
      → minimum r = p biologically independent states;
    - scalar readouts y_i = f_iᵀ M h_i: minimum kp observations, unique
      ⟺ the rank-one matrices f_i h_iᵀ span R^{k×p};
    - through a readout Gᵀ (observing Gᵀ M h_i): additionally needs rank G = k.
    """
    return {
        "vector_min_observations": p,
        "vector_condition": "rank([h_1..h_r]) = p — p linearly independent h states",
        "scalar_min_observations": k * p,
        "scalar_condition": "span{f_i h_iᵀ} = R^{k×p}",
        "readout_condition": "rank G = k",
        "single_state_note": "with one fixed h = h0, M is determined only on span(h0): "
        "an affine family of dimension k(p−1) — never identifiable",
    }


def is_M_identified(H: np.ndarray, G: np.ndarray | None = None) -> bool:
    """Check the data-side rank conditions on the observation design.

    ``H``: p×r matrix whose columns are the observed h states.
    ``G``: the formulation map (k×n); required full row rank when the
    readout passes through Gᵀ.
    """
    H = np.asarray(H, dtype=float)
    p = H.shape[0]
    identified = int(np.linalg.matrix_rank(H)) == p
    if G is not None:
        G = np.asarray(G, dtype=float)
        identified = identified and int(np.linalg.matrix_rank(G)) == G.shape[0]
    return bool(identified)


def single_state_ambiguity_dimension(k: int, p: int) -> int:
    """dim{M : M h0 = v} = k(p−1) for h0 ≠ 0 — the RY-17 non-identifiability."""
    return k * (p - 1)
