"""§3.4 — Orthogonal projection onto the subspace spanned by A's columns.

P = A (A^T A)^{-1} A^T projects a raw user response point (in R^n) onto the
subspace of *existing* perfumes; the projected point is the closest
achievable recommendation (shortest euclidean distance).  Requires linearly
independent columns of A — the same injectivity constraint as §2.4.
"""

from __future__ import annotations

import numpy as np

__all__ = ["orthogonal_projection_matrix", "project_user", "nearest_achievable"]


def orthogonal_projection_matrix(A, ridge: float = 0.0) -> np.ndarray:
    """P = A (A^T A)^{-1} A^T, an n x n symmetric idempotent projector.

    ``ridge`` > 0 adds a Tikhonov term (A^T A + lambda I)^{-1}, the §12.1
    regularization guard for near-dependent catalogs.
    """
    A = np.asarray(A, dtype=float)
    gram = A.T @ A
    if ridge:
        gram = gram + ridge * np.eye(gram.shape[0])
    try:
        inv = np.linalg.inv(gram)
    except np.linalg.LinAlgError as exc:  # pragma: no cover - guarded upstream
        raise ValueError(
            "(A^T A) is singular: columns of A are linearly dependent (§2.4 injectivity violated)"
        ) from exc
    return A @ inv @ A.T


def project_user(raw_user_point, A, ridge: float = 0.0) -> np.ndarray:
    """Project a raw user point in R^n onto the perfume subspace."""
    P = orthogonal_projection_matrix(A, ridge=ridge)
    return P @ np.asarray(raw_user_point, dtype=float).ravel()


def nearest_achievable(raw_user_point, A, perfume_names=None, ridge: float = 0.0):
    """§3.4 — project the raw user point onto the perfume subspace.

    The projected point *is* the best achievable recommendation expressed as
    a combination over existing perfumes (shortest distance into the
    feasible world); the single closest existing perfume is the one with the
    largest coefficient in that combination.

    Returns ``(projected_point, best_index, distance_to_raw)``.
    """
    A = np.asarray(A, dtype=float)
    projected = project_user(raw_user_point, A, ridge=ridge)
    best = int(np.argmax(projected))
    dist = float(np.linalg.norm(projected - np.asarray(raw_user_point, dtype=float).ravel()))
    return projected, best, dist
