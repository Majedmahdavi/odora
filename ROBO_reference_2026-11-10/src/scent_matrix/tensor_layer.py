"""§10 — The tensor transition: when a third axis is needed and when the
operator approach replaces it.

§10.2 third axis candidates: occasion (party/work/sport), temperature
layers, time (day/night), season.  §10.3: CP and Tucker decompositions are
the higher-dimensional SVD.  §10.4 final architecture decision: the
operator approach (§7/§8/§9) for continuous variables — explicit tensor
storage is a "memory/computation catastrophe"; the tensor keeps a role only
as the *store* of matrices for discrete, finite contexts (occasion), with
CP/Tucker as the future analysis horizon.
"""

from __future__ import annotations

import numpy as np
import tensorly as tl
from tensorly.decomposition import parafac, tucker

__all__ = ["ContextTensor", "tensor_policy"]


def tensor_policy(variable: str) -> str:
    """§10.4 — encode the architecture's decision rule.

    Continuous context variables (temperature, time-of-day) -> operator;
    discrete finite contexts (occasion: party/work/sport, season) -> tensor
    storage is legitimate.
    """
    continuous = {"temperature", "time", "hour", "humidity"}
    discrete = {"occasion", "season", "daypart"}
    v = variable.lower()
    if v in continuous:
        return "operator"
    if v in discrete:
        return "tensor"
    raise ValueError(f"unknown context variable {variable!r} — classify it first (§10.4)")


class ContextTensor:
    """A discrete-context store: perfume x feature x context slices, with
    CP / Tucker decompositions (§10.3)."""

    def __init__(self, data: np.ndarray, context_labels: list[str], perfume_names=None, feature_names=None):
        data = np.asarray(data, dtype=float)
        if data.ndim != 3:
            raise ValueError("context tensor must be 3-D (perfume x feature x context)")
        if data.shape[2] != len(context_labels):
            raise ValueError("context labels must match the third axis")
        self.data = data
        self.context_labels = list(context_labels)
        self.perfume_names = perfume_names
        self.feature_names = feature_names

    # -- the "notebook of pages" intuition (§10.1) ---------------------------
    def slice_for(self, context_label: str) -> np.ndarray:
        """One page of the notebook: the A-matrix of one discrete context."""
        return self.data[:, :, self.context_labels.index(context_label)]

    @classmethod
    def from_matrices(cls, matrices: dict[str, np.ndarray]) -> "ContextTensor":
        """Stack context-labeled matrices into one tensor."""
        labels = list(matrices.keys())
        pages = [np.asarray(matrices[l], dtype=float) for l in labels]
        shape = pages[0].shape
        if any(p.shape != shape for p in pages):
            raise ValueError("all context matrices must share shape")
        return cls(np.stack(pages, axis=2), labels)

    # -- §10.3 decompositions --------------------------------------------------
    def cp(self, rank: int, seed: int = 0):
        """CP (CANDECOMP/PARAFAC) decomposition — sums of rank-one tubes."""
        tl.set_backend("numpy")
        weights, factors = parafac(
            self.data, rank=rank, init="random", random_state=seed,
            n_iter_max=3000, tol=1e-12,
        )
        return weights, factors

    def tucker(self, ranks, seed: int = 0):
        """Tucker decomposition — core tensor times factor matrices."""
        tl.set_backend("numpy")
        core, factors = tucker(self.data, rank=ranks, init="random", random_state=seed)
        return core, factors

    def reconstruct_cp(self, rank: int, seed: int = 0) -> np.ndarray:
        tl.set_backend("numpy")
        weights, factors = self.cp(rank, seed)
        return tl.cp_to_tensor((weights, factors))

    def reconstruction_error_cp(self, rank: int, seed: int = 0) -> float:
        return float(np.linalg.norm(self.data - self.reconstruct_cp(rank, seed)) / np.linalg.norm(self.data))
