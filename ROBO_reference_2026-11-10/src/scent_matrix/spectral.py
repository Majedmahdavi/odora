"""§4 — Spectral decomposition: SVD, eigen-perfumes, rank-k, collisions,
matrix completion.

A = U Sigma V^T (§4.1).  Rows of V^T are the "eigen-perfumes" — the basis of
the fragrance space; Sigma separates information from noise; the rank-k
approximation (§4.3, PCA) buys robustness against contradictory user
answers; §4.4 detects practically-identical perfumes (collision avoidance);
§4.5 completes missing entries via low-rank structure (Netflix logic).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

__all__ = ["SpectralEngine", "matrix_completion"]


@dataclass
class SpectralEngine:
    """Full spectral toolkit over a feature matrix A."""

    A: np.ndarray

    def __post_init__(self):
        self.A = np.asarray(self.A, dtype=float)
        # economy SVD: U (n x k), s (k,), Vt (k x m), k = min(n, m)  — §4.1
        self.U, self.s, self.Vt = np.linalg.svd(self.A, full_matrices=False)

    # -- §4.1 factors -------------------------------------------------------
    @property
    def eigen_perfumes(self) -> np.ndarray:
        """Rows of V^T — pure olfactory concepts, the fragrance-space basis."""
        return self.Vt

    @property
    def singular_values(self) -> np.ndarray:
        """Sigma diagonal: 'information content' of each conceptual axis."""
        return self.s

    @property
    def concept_coordinates(self) -> np.ndarray:
        """U — how each real perfume is built from the hidden concepts."""
        return self.U

    def variance_explained(self) -> np.ndarray:
        """Share of total variance carried by each component (§4.2 eigenvalue
        = 'how powerful the concept is' in the database)."""
        var = self.s**2
        return var / var.sum()

    # -- §4.2 eigenvalue of the covariance view ------------------------------
    def covariance_eigen(self) -> tuple[np.ndarray, np.ndarray]:
        """Eigen-decomposition of the symmetric covariance A^T A.

        For a symmetric matrix the eigenvectors are orthogonal (§4.4 rule 1);
        eigenvalues equal sigma_i^2.
        """
        C = self.A.T @ self.A
        w, Q = np.linalg.eigh(C)
        order = np.argsort(-w)
        return w[order], Q[:, order]

    # -- §4.3 rank-k approximation / PCA -------------------------------------
    def rank_k(self, k: int) -> np.ndarray:
        """A_k = U_k Sigma_k V_k^T — keep only the k strong concepts."""
        if not 1 <= k <= len(self.s):
            raise ValueError("k must be within [1, min(n, m)]")
        return self.U[:, :k] @ np.diag(self.s[:k]) @ self.Vt[:k, :]

    def optimal_k(self, threshold: float = 0.95) -> int:
        """Smallest k whose components explain >= threshold of the variance —
        the information/noise boundary of §4.1."""
        cum = np.cumsum(self.variance_explained())
        return int(np.searchsorted(cum, threshold) + 1)

    def denoise(self, threshold: float = 0.95) -> np.ndarray:
        """Work with A_k, not raw A (design rule of §4.3)."""
        return self.rank_k(self.optimal_k(threshold))

    # -- §4.4 collision avoidance ---------------------------------------------
    def detect_collisions(self, cosine_threshold: float = 0.995, eigenvalue_rel_tol: float = 0.05):
        """Perfumes projected onto the same eigenvector with near eigenvalues
        are practically one perfume -> ask the data team for more
        distinguishing features (corrective action of §4.4).
        """
        # coordinates of perfumes on the eigen-perfume basis (rows of V^T)
        coords = self.A @ self.Vt.T  # n x k
        max_comp = np.argmax(np.abs(coords), axis=1)
        collisions = []
        n = coords.shape[0]
        # vectorized per component (chunked BLAS): the pairwise loop is
        # infeasible at catalog scale (40k perfumes)
        block = max(1, int(2e7 // max(n, 1)))
        for comp in range(coords.shape[1]):
            members = np.where(max_comp == comp)[0]
            if members.size < 2:
                continue
            sub = coords[members]
            strengths = np.abs(sub[:, comp])
            norms = np.linalg.norm(sub, axis=1)
            unit = np.divide(sub, norms[:, None], out=np.zeros_like(sub), where=norms[:, None] > 0)
            for start in range(0, members.size, block):
                stop = min(start + block, members.size)
                sim = unit[start:stop] @ unit.T
                for bi in range(stop - start):
                    i_local = start + bi
                    js = np.where(sim[bi, i_local + 1 :] > cosine_threshold)[0] + i_local + 1
                    for j_local in js:
                        i, j = int(members[i_local]), int(members[j_local])
                        si, sj = strengths[i_local], strengths[j_local]
                        same_strength = abs(si - sj) / (max(si, sj) + 1e-12) <= eigenvalue_rel_tol
                        collisions.append(
                            {
                                "perfume_i": i,
                                "perfume_j": j,
                                "component": comp,
                                "cosine": float(sim[bi, j_local]),
                                "strength_i": float(si),
                                "strength_j": float(sj),
                                "same_eigenvalue_band": bool(same_strength),
                            }
                        )
                        if len(collisions) >= 5000:
                            return collisions  # capped summary at catalog scale
        return collisions

    # -- §4.5 matrix completion ------------------------------------------------
    def complete(self, mask_missing, iterations: int = 50, k: int | None = None):
        """Fill missing entries with the best low-rank guess (§4.5).

        ``mask_missing`` is boolean, True where an entry is unknown.
        Hard-impute iteration: fill with the rank-k approximation of the
        currently completed matrix, keep known entries fixed.
        """
        return matrix_completion(self.A, mask_missing, iterations=iterations, k=k)


def matrix_completion(A_with_nan, mask_missing=None, iterations: int = 50, k: int | None = None):
    """§4.5 — low-rank (SVD-style) completion of a sparse matrix.

    Missing entries stay decisions of the *system* (best mathematical guess,
    Netflix logic); known entries are never altered.
    """
    A = np.array(A_with_nan, dtype=float)
    if mask_missing is None:
        mask_missing = np.isnan(A)
    else:
        mask_missing = np.asarray(mask_missing, dtype=bool)
    known = ~mask_missing
    filled = np.where(known, A, 0.0)
    col_means = np.where(known.sum(axis=0) > 0, filled.sum(axis=0) / np.maximum(known.sum(axis=0), 1), 0.0)
    filled = np.where(known, A, np.broadcast_to(col_means, A.shape))
    for _ in range(iterations):
        eng = SpectralEngine(filled)
        kk = k or eng.optimal_k()
        guess = eng.rank_k(min(kk, len(eng.s)))
        new = np.where(known, A, guess)
        if np.allclose(new, filled, atol=1e-10):
            filled = new
            break
        filled = new
    return filled
