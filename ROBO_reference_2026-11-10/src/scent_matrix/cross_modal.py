"""§5 — Cross-modal mapping: sensory space -> fragrance space.

§5.1 linear operator y = L x; §5.2 well-definedness critique (kernel trick
as the sanctioned escape for non-linearity); §5.3 practical embedding M_S
(N x 2, columns = weight of audio frequency f and color c on each of the N
features); §5.4 metabolic embedding M_B and the prior-weight matrix W
(biological data bend the *search space* — Bayesian prior, cold-start
advantage); §5.5 surjective-but-not-injective analysis: ker(L) != 0 is the
"ambiguity region" and its size diagnoses a non-discriminative feature
space.
"""

from __future__ import annotations

import numpy as np

__all__ = [
    "CrossModalMap",
    "SensoryEmbedding",
    "MetabolicEmbedding",
    "PriorWeight",
    "kernel_cross_modal_map",
]


class CrossModalMap:
    """§5.1 — a linear operator L: R^k (senses) -> R^m (fragrance features)."""

    def __init__(self, L: np.ndarray):
        self.L = np.asarray(L, dtype=float)
        if self.L.ndim != 2:
            raise ValueError("L must be a 2-D operator matrix")

    def __call__(self, x) -> np.ndarray:
        x = np.asarray(x, dtype=float).ravel()
        if x.shape[0] != self.L.shape[1]:
            raise ValueError("input dimension mismatch")
        return self.L @ x

    # -- §5.2 kernel trick escape hatch --------------------------------------
    @staticmethod
    def kernelized(L: np.ndarray, X: np.ndarray, Y: np.ndarray, gamma: float = 1.0, lam: float = 1e-3):
        """Kernel ridge regression L_phi: senses -> fragrance features.

        Used when the frequency<->molecular-weight style relation is *not*
        linear: learn a non-linear map that is linear in the RBF-induced
        Hilbert space (the standard remedy named in §5.2).  ``X``: k-dim
        sensory inputs, ``Y``: m-dim fragrance targets.
        """
        X = np.atleast_2d(np.asarray(X, dtype=float))
        Y = np.atleast_2d(np.asarray(Y, dtype=float))
        if X.shape[0] != Y.shape[0]:
            raise ValueError("X and Y must have the same number of samples")
        n = X.shape[0]
        r2 = (
            np.sum(X**2, axis=1)[:, None]
            + np.sum(X**2, axis=1)[None, :]
            - 2.0 * X @ X.T
        )
        K = np.exp(-gamma * r2)
        alpha = np.linalg.solve(K + lam * np.eye(n), Y)
        return {"X_train": X, "alpha": alpha, "gamma": gamma, "L_linear": np.asarray(L, dtype=float)}

    # -- §5.5 kernel / ambiguity analysis --------------------------------------
    def kernel_space(self, tol: float = 1e-10) -> np.ndarray:
        """ker(L) = {x != 0 : Lx = 0} — the ambiguity region of the map."""
        return null_space(self.L, tol)

    def ambiguity_dimension(self, tol: float = 1e-10) -> int:
        """dim ker(L): 0 => injective; > 0 => distinct profiles can collide."""
        return self.kernel_space(tol).shape[1]

    def is_surjective(self, tol: float = 1e-10) -> bool:
        return np.linalg.matrix_rank(self.L, tol=tol) == self.L.shape[0]

    def diagnose(self, tol: float = 1e-10) -> dict:
        """Structural report of §5.5: ambiguity region + discriminativeness."""
        return {
            "injective": self.ambiguity_dimension(tol) == 0,
            "surjective": self.is_surjective(tol),
            "ambiguity_dimension": self.ambiguity_dimension(tol),
            "kernel_basis": self.kernel_space(tol),
        }


def null_space(M: np.ndarray, tol: float = 1e-10) -> np.ndarray:
    u, s, vt = np.linalg.svd(np.asarray(M, dtype=float))
    rank = int((s > tol).sum())
    return vt[rank:].T


class SensoryEmbedding:
    """§5.3 — M_S in R^{N x 2}: embed [f, c] (frequency, color) into R^N.

    Column 1 = effect of audio frequency on each fragrance feature,
    column 2 = effect of color.  The operation's architecture name is
    "embedding" — embedding the sensory space into the fragrance space.
    """

    def __init__(self, M_S: np.ndarray):
        self.M_S = np.asarray(M_S, dtype=float)
        if self.M_S.ndim != 2 or self.M_S.shape[1] != 2:
            raise ValueError("M_S must be N x 2 (columns: frequency, color)")

    def __call__(self, f, c) -> np.ndarray:
        """v_sensory = M_S [f, c]^T."""
        x = np.array([f, c], dtype=float)
        return self.M_S @ x


class MetabolicEmbedding:
    """§5.4 — M_B: biological/lifestyle variables (skin pH, diet, ...) mapped
    into the fragrance feature space, mirroring M_S."""

    def __init__(self, M_B: np.ndarray, variable_names: list[str] | None = None):
        self.M_B = np.asarray(M_B, dtype=float)
        if self.M_B.ndim != 2:
            raise ValueError("M_B must be 2-D (N x bio)")
        self.variable_names = variable_names or [f"bio_{j + 1}" for j in range(self.M_B.shape[1])]

    def __call__(self, bio_vector) -> np.ndarray:
        v = np.asarray(bio_vector, dtype=float).ravel()
        if v.shape[0] != self.M_B.shape[1]:
            raise ValueError("bio vector dimension mismatch")
        return self.M_B @ v


class PriorWeight:
    """§5.4 — the metabolic prior as a weight matrix W over the search space.

    Biologically-informed weights bend the search toward the region
    compatible with the user's body chemistry instead of filtering hard.
    """

    def __init__(self, W: np.ndarray):
        self.W = np.asarray(W, dtype=float)

    def __call__(self, x_user) -> np.ndarray:
        x = np.asarray(x_user, dtype=float).ravel()
        return self.W @ x


def kernel_cross_modal_map(fitted: dict, x_new) -> np.ndarray:
    """Apply a kernelized (RBF/Hilbert-space) cross-modal map to a new input."""
    X, alpha, gamma = fitted["X_train"], fitted["alpha"], fitted["gamma"]
    x = np.asarray(x_new, dtype=float).ravel()
    r2 = np.sum(X**2, axis=1) - 2.0 * X @ x + float(x @ x)
    K = np.exp(-gamma * r2)
    return K @ alpha
