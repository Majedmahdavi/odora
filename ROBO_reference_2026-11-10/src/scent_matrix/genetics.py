"""§8.7 + part 2 §13.1 — Genetics as a hard constraint, not a scorer.

Genetics does not explain preference; it *limits choice* — a user's
sensitivity to a chemical means perfumes containing it are removed, not
merely down-scored.  Mathematical mechanism: a filtering diagonal matrix
(hard zeroing) — the same structural pattern as masks/scaling operators
but playing a hard-constraint role.  Structurally: adding genetics appends
only a new block (B_Gen) on F_total's diagonal and a new constraint in
layer 2, leaving the trauma/temperature logic untouched.
"""

from __future__ import annotations

import numpy as np

__all__ = ["GeneticConstraint"]


class GeneticConstraint:
    """D_gen: diagonal hard filter over features (or an indicator over
    perfumes) derived from sensitivity/allergy markers."""

    def __init__(self, keep_mask):
        keep = np.asarray(keep_mask, dtype=float)
        if not np.all(np.isin(keep, (0.0, 1.0))):
            raise ValueError("hard constraint entries must be 0 (remove) or 1 (keep)")
        self.keep = keep

    @classmethod
    def from_allergies(cls, feature_names, allergic_to: list[str]) -> "GeneticConstraint":
        base = {n: 1.0 for n in feature_names}
        for n in allergic_to:
            if n not in base:
                raise KeyError(f"unknown feature {n!r}")
            base[n] = 0.0
        return cls(np.array([base[n] for n in feature_names]))

    def matrix(self) -> np.ndarray:
        return np.diag(self.keep)

    def apply_to_features(self, A) -> np.ndarray:
        """Zero out forbidden feature columns (diagonal filter from the right)."""
        A = np.asarray(A, dtype=float)
        return A * self.keep[None, :]

    def filter_perfumes(self, A, molecule_matrix=None, allergic_molecules: list[str] | None = None,
                        molecule_names: list[str] | None = None) -> np.ndarray:
        """Row-level removal: perfumes *containing* an allergen molecule are
        removed entirely (hard constraint semantics, not soft scoring).

        Returns the boolean row-mask of surviving perfumes when a molecule
        matrix is supplied; otherwise the feature-filtered matrix.
        """
        A = np.asarray(A, dtype=float)
        if molecule_matrix is None:
            return self.apply_to_features(A)
        mol = np.asarray(molecule_matrix, dtype=float)
        bad = np.zeros(mol.shape[0], dtype=bool)
        for m in allergic_molecules or []:
            j = molecule_names.index(m)
            bad |= mol[:, j] > 0
        return ~bad
