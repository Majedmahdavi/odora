"""§2 — Perfume feature matrix A (n perfumes x m features).

Rows are perfume fingerprints in R^m, columns are feature distributions,
entries a_ij in [0, 1] (§2.2 construction rules).  §2.4 requires A to be
free of linear dependence (injective data) — enforced by
:meth:`FeatureMatrix.check_injectivity`.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

__all__ = ["FeatureMatrix"]


@dataclass
class FeatureMatrix:
    """§2.1 — A in R^{n x m}: rows = perfumes, columns = features."""

    data: np.ndarray
    perfume_names: list[str] | None = None
    feature_names: list[str] | None = None

    def __post_init__(self):
        self.data = np.asarray(self.data, dtype=float)
        if self.data.ndim != 2:
            raise ValueError("A must be a 2-D matrix (n perfumes x m features)")
        n, m = self.data.shape
        if n == 0 or m == 0:
            raise ValueError("A must have at least one perfume and one feature")
        if self.perfume_names is None:
            self.perfume_names = [f"perfume_{i + 1}" for i in range(n)]
        if self.feature_names is None:
            self.feature_names = [f"feature_{j + 1}" for j in range(m)]
        if len(self.perfume_names) != n or len(self.feature_names) != m:
            raise ValueError("name lists must match matrix shape")

    # -- §2.2 construction rules -------------------------------------------
    @property
    def n_perfumes(self) -> int:
        return self.data.shape[0]

    @property
    def m_features(self) -> int:
        return self.data.shape[1]

    def row(self, i: int) -> np.ndarray:
        """Fingerprint (row vector) of perfume i."""
        return self.data[i]

    def column(self, j: int) -> np.ndarray:
        """Distribution of feature j over the catalog."""
        return self.data[:, j]

    def check_normalized(self, atol: float = 1e-9) -> bool:
        """§1.3 — every base entry lies in [0, 1]."""
        return bool(np.all(self.data >= -atol) and np.all(self.data <= 1 + atol))

    # -- §2.4 / §12.5 data-quality constraint --------------------------------
    def check_injectivity(self, cond_threshold: float = 1e6, corr_threshold: float = 0.999):
        """§2.4 — A must not be linearly dependent; perfumes distinct enough.

        Returns a report dict:
        - ``column_rank``: rank of A (== m required: columns independent)
        - ``condition_number``: cond(A^T A); huge => (A^T A)^{-1} unusable (§3.4)
        - ``near_duplicate_columns``: feature pairs correlated above threshold
        - ``near_duplicate_rows``: perfume pairs (cosine > corr_threshold)
        - ``injective``: overall verdict for the data team
        """
        A = self.data
        rank = int(np.linalg.matrix_rank(A))
        cond = float(np.linalg.cond(A.T @ A)) if A.shape[0] >= A.shape[1] else float("inf")
        dup_cols = []
        if A.shape[1] > 1:
            C = np.corrcoef(A, rowvar=False)
            for j in range(A.shape[1]):
                for k in range(j + 1, A.shape[1]):
                    if abs(C[j, k]) > corr_threshold:
                        dup_cols.append((self.feature_names[j], self.feature_names[k], float(C[j, k])))
        dup_rows = []
        n = A.shape[0]
        if n > 1:
            # vectorized (chunked BLAS): catalog scale makes the pairwise
            # Python loop infeasible (40k perfumes -> 1.6B pairs)
            norms = np.linalg.norm(A, axis=1)
            unit = np.divide(A, norms[:, None], out=np.zeros_like(A), where=norms[:, None] > 0)
            block = max(1, int(2e7 // max(n, 1)))  # ~160MB per block
            for start in range(0, n, block):
                stop = min(start + block, n)
                sim = unit[start:stop] @ unit.T
                for bi in range(stop - start):
                    row = start + bi
                    js = np.where(sim[bi, row + 1 :] > corr_threshold)[0] + row + 1
                    for j in js:
                        dup_rows.append((self.perfume_names[row], self.perfume_names[int(j)], float(sim[bi, j])))
                        if len(dup_rows) > 200:
                            break
                if len(dup_rows) > 200:
                    dup_rows = dup_rows[:200]  # summary sample, not the full quadratic list
                    break
            dup_rows = dup_rows[:200]
        injective = rank == A.shape[1] and not dup_rows and np.isfinite(cond) and cond < cond_threshold
        return {
            "column_rank": rank,
            "columns": int(A.shape[1]),
            "condition_number": cond,
            "near_duplicate_columns": dup_cols,
            "near_duplicate_rows": dup_rows,
            "injective": bool(injective),
        }

    def gram(self) -> np.ndarray:
        """A^T A — the matrix inverted by the projection operator (§3.4)."""
        return self.data.T @ self.data
