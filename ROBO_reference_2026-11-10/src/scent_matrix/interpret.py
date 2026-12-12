"""§12.5 (ML requirement) + part 2 §10.2 — Interpretability.

The ML team must not deliver only accuracy: it must be able to explain
*mathematically* why perfume X was proposed to user Y.  Because the core is
a content-based dot product, every score decomposes exactly into per-
feature contributions.
"""

from __future__ import annotations

import numpy as np

__all__ = ["explain_score", "explain_ranking"]


def explain_score(perfume_row, effective_need, feature_names=None, top: int | None = None):
    """Decompose s_i = sum_j (A ⊙ M)_ij (W u)_j into per-feature terms."""
    a = np.asarray(perfume_row, dtype=float).ravel()
    u = np.asarray(effective_need, dtype=float).ravel()
    if a.size != u.size:
        raise ValueError("row and need must share the feature dimension")
    names = feature_names or [f"f{j + 1}" for j in range(a.size)]
    contributions = a * u
    order = np.argsort(-np.abs(contributions))
    items = [
        {"feature": names[int(j)], "perfume_value": float(a[j]), "need": float(u[j]),
         "contribution": float(contributions[j])}
        for j in order[: top or a.size]
    ]
    return {"total": float(contributions.sum()), "parts": items}


def explain_ranking(A, effective_need, perfume_names=None, feature_names=None, top_perfumes: int = 3):
    A = np.asarray(A, dtype=float)
    u = np.asarray(effective_need, dtype=float).ravel()
    names = perfume_names or [f"perfume_{i + 1}" for i in range(A.shape[0])]
    S = A @ u
    order = np.argsort(-S)
    return [
        {"rank": r + 1, "perfume": names[int(i)], "score": float(S[i]),
         "explanation": explain_score(A[i], u, feature_names, top=3)}
        for r, i in enumerate(order[:top_perfumes])
    ]
