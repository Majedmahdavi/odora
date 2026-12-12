"""§3 — From questionnaire to score: S = A V^T, cosine similarity, ranking.

§3.2 scoring mechanism (content-based filtering core), §3.3 similarity
geometry (cosine over euclidean — direction beats magnitude), §3.4 lives in
``projection.py``.
"""

from __future__ import annotations

import numpy as np

__all__ = ["score", "cosine_similarity", "euclidean_distance", "rank"]


def score(A, V):
    """§3.2 — S = A x V^T in R^n.

    ``s_i = <a_i, u>``: the score of perfume i is the dot product of its
    fingerprint with the user's ideal-perfume vector.  The formula never
    changes as the number of questions grows (scale rule, §3.2).
    """
    A = np.asarray(A, dtype=float)
    V = np.asarray(V, dtype=float)
    if V.ndim == 1:
        V = V.reshape(1, -1)
    if A.shape[1] != V.shape[1]:
        raise ValueError(f"shape mismatch: A is {A.shape}, V is {V.shape}")
    return (A @ V.T).ravel()


def cosine_similarity(u, p) -> float:
    """§3.3 — cos(theta) = <u, p> / (||u|| ||p||): direction-only agreement.

    A user who enters all answers 10x larger than a quiet user has the same
    taste if the *ratios* agree; cosine sees exactly that (unit-sphere
    projection u_hat . p_hat).
    """
    u = np.asarray(u, dtype=float).ravel()
    p = np.asarray(p, dtype=float).ravel()
    nu, np_ = np.linalg.norm(u), np.linalg.norm(p)
    if nu == 0 or np_ == 0:
        raise ValueError("cosine similarity is undefined for zero vectors")
    return float(np.dot(u, p) / (nu * np_))


def euclidean_distance(u, p) -> float:
    """§3.3(a) — L2 distance, kept only where the architecture uses it:
    shortest-distance-to-subspace (§3.4) and the weighted cost term (part 2 §17)."""
    u = np.asarray(u, dtype=float).ravel()
    p = np.asarray(p, dtype=float).ravel()
    return float(np.linalg.norm(u - p))


def rank(A, V, top: int | None = None):
    """§14 step 12 — sort S descending into the recommendation ranking."""
    S = score(A, V)
    order = np.argsort(-S)
    return [(int(i), float(S[i])) for i in order[: top if top else len(S)]]
