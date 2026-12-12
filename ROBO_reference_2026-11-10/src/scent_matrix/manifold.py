"""§11.7 + part 2 §10 (task 4) — Manifold learning: the latent space where
chemistry and psychology get translated.

When scattered qualitative user data is mapped onto hard chemistry
(hormones, formulations), manifold learning discovers e.g. "trauma A always
correlates with higher cortisol and lower absorption of heavy molecules"
— the system gradually learns the *meaning* of each chemical combination
for each biological profile: a translator between chemistry and
psychology.  This module provides a concrete, tested realization with
scikit-learn (Isomap / Locally Linear Embedding) over paired
(psychology, biology) observations.
"""

from __future__ import annotations

import numpy as np
from sklearn.manifold import Isomap

__all__ = ["ChemPsychTranslator", "paired_manifold_embedding"]


def paired_manifold_embedding(X: np.ndarray, n_components: int = 2, n_neighbors: int = 5):
    """Embed paired observations (rows = users: [psych | bio] columns) into
    a low-dimensional latent space via Isomap."""
    X = np.asarray(X, dtype=float)
    if X.shape[0] <= n_neighbors:
        raise ValueError("need more observations than neighbors")
    iso = Isomap(n_components=n_components, n_neighbors=n_neighbors)
    return iso.fit_transform(X)


class ChemPsychTranslator:
    """Learn the psychology <-> biology coupling, discovered on the latent
    manifold and fitted as a ridge map in input space.

    Given paired observations (psychology vectors Psi, biology vectors h):
    - Isomap embeds the *joint* psych|bio table — the latent-space analysis
      that discovers the coupling structure (the §11.7 translator picture);
    - a ridge regression Psi -> h provides the predictive map — the
      data-driven realization of the T matrix (§11.4) whose free entries ML
      fills (§14 step 13).  The regression lives in input space because
      Isomap coordinates are not stable out-of-sample.
    """

    def __init__(self, n_components: int = 2, n_neighbors: int = 5, ridge: float = 1e-6):
        self.n_components = n_components
        self.n_neighbors = n_neighbors
        self.ridge = ridge

    def fit(self, Psi, h):
        self.Psi = np.atleast_2d(np.asarray(Psi, dtype=float))
        self.h = np.atleast_2d(np.asarray(h, dtype=float))
        if self.Psi.shape[0] != self.h.shape[0]:
            raise ValueError("paired observations must align")
        joint = np.hstack([self.Psi, self.h])
        self.embedding_ = paired_manifold_embedding(joint, self.n_components, self.n_neighbors)
        X = np.hstack([self.Psi, np.ones((self.Psi.shape[0], 1))])
        gram = X.T @ X + self.ridge * np.eye(X.shape[1])
        self.W_ = np.linalg.solve(gram, X.T @ self.h)
        return self

    def predict_bio(self, Psi_new):
        Psi_new = np.atleast_2d(np.asarray(Psi_new, dtype=float))
        X = np.hstack([Psi_new, np.ones((len(Psi_new), 1))])
        return X @ self.W_

    def learned_hormone_map(self) -> np.ndarray:
        """The fitted psychology -> biology matrix (data-driven T of §11.4)."""
        return self.W_
