"""§6 — Subspace integration: direct sum, weighted vector summation (path A)
and feature concatenation (path B, the ML-preferred route).

§6.1: V = V_cross-modal ⊕ V_metabolic ⊕ V_psychological (Axler ch. 5):
each subspace gets independent modeling/data/optimization; only the
composition rules tie them together.  §6.2 path A combines *outputs*
(score vectors in perfume space) as a weighted linear combination
y_final = w1 yC + w2 yB + w3 yP.  §6.3 path B concatenates *inputs* into
the augmented vector X_user = [sensory | bio | psych]^T and maps them with
one big W.  Governing rule: block decomposition, never one giant
unstructured matrix.
"""

from __future__ import annotations

import numpy as np

__all__ = ["DirectSumSpace", "vector_summation", "feature_concatenation"]


class DirectSumSpace:
    """§6.1 — V = V1 ⊕ V2 ⊕ ... : named, independent subspaces."""

    def __init__(self, names: list[str], dims: list[int]):
        if len(names) != len(dims):
            raise ValueError("names and dims must align")
        if any(d <= 0 for d in dims):
            raise ValueError("subspace dimensions must be positive")
        self.names = list(names)
        self.dims = list(dims)
        self.offsets = np.cumsum([0] + self.dims[:-1]).tolist()

    @property
    def total_dimension(self) -> int:
        return int(sum(self.dims))

    def place(self, subspace_index: int, vector) -> np.ndarray:
        """Embed a subspace vector at its slot inside the direct-sum space."""
        v = np.asarray(vector, dtype=float).ravel()
        if v.shape[0] != self.dims[subspace_index]:
            raise ValueError("vector dimension mismatch with subspace")
        out = np.zeros(self.total_dimension)
        out[self.offsets[subspace_index] : self.offsets[subspace_index] + self.dims[subspace_index]] = v
        return out

    def extract(self, subspace_index: int, x) -> np.ndarray:
        x = np.asarray(x, dtype=float).ravel()
        return x[self.offsets[subspace_index] : self.offsets[subspace_index] + self.dims[subspace_index]]

    def block_diagonal(self, blocks: list[np.ndarray]) -> np.ndarray:
        """diag(B1, B2, ...) acting on the direct-sum space — zeros off the
        diagonal guarantee cross-subspace independence (§9.1)."""
        for i, B in enumerate(blocks):
            if B.shape != (self.dims[i], self.dims[i]):
                raise ValueError(f"block {i} shape {B.shape} != {(self.dims[i], self.dims[i])}")
        return np.block(
            [
                [
                    blocks[i] if i == j else np.zeros((self.dims[i], self.dims[j]))
                    for j in range(len(blocks))
                ]
                for i in range(len(blocks))
            ]
        )


def vector_summation(y_C, y_B, y_P, w1: float, w2: float, w3: float) -> np.ndarray:
    """§6.2 path A — y_final = w1 yC + w2 yB + w3 yP.

    Each subsystem is separately tunable by the ML team via its own w_i.
    """
    y_C = np.asarray(y_C, dtype=float).ravel()
    y_B = np.asarray(y_B, dtype=float).ravel()
    y_P = np.asarray(y_P, dtype=float).ravel()
    if not (y_C.shape == y_B.shape == y_P.shape):
        raise ValueError("score vectors must share the perfume-space dimension")
    return w1 * y_C + w2 * y_B + w3 * y_P


def feature_concatenation(sensory, bio, psych) -> np.ndarray:
    """§6.3 path B — X_user = [x1, x2 | x3, x4 | x5, ...]^T (augmented vector,
    the ML-preferred integration that the big matrix W consumes)."""
    parts = [np.asarray(p, dtype=float).ravel() for p in (sensory, bio, psych)]
    return np.concatenate(parts)
