"""§1 — Master Feature Space F = R^N and §12.2 normalization.

Every question and every concept of the project is one dimension of a single
vector space (§1.1).  All base-space values are normalized to [0, 1]
(§1.3); the only sanctioned exception is the penalty entries of context
vectors (§7.5) which may go negative.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

__all__ = ["FeatureSpace", "minmax_normalize", "denormalize"]


def minmax_normalize(x, lo, hi):
    """§12.2 — z = (x - min(x)) / (max(x) - min(x)) mapping [lo, hi] -> [0, 1].

    ``lo``/``hi`` are the *reference* min/max of the feature (DS-A2 registry),
    not of the sample, so that normalization is stable across users.
    """
    x = np.asarray(x, dtype=float)
    lo = np.asarray(lo, dtype=float)
    hi = np.asarray(hi, dtype=float)
    span = hi - lo
    if np.any(span <= 0):
        raise ValueError("max(x) must be strictly greater than min(x) for every feature")
    return (x - lo) / span


def denormalize(z, lo, hi):
    """Inverse of :func:`minmax_normalize`: [0, 1] -> [lo, hi]."""
    z = np.asarray(z, dtype=float)
    lo = np.asarray(lo, dtype=float)
    hi = np.asarray(hi, dtype=float)
    return lo + z * (hi - lo)


@dataclass
class FeatureSpace:
    """§1.2 — the master feature space F = R^N.

    A named basis for the N chemical/perceptual features (linalool
    concentration, spiciness, longevity, sillage, coolness, ...).  Every
    subsystem (sensory / metabolic / psychological) is a subspace of this
    space, every perfume a point, every user preference a direction.

    Each feature carries reference min/max values used for the global
    min-max normalization rule (§12.2) so that a body temperature of 37
    never numerically crushes a trauma coefficient of 0.2.
    """

    names: list[str]
    units: list[str] = field(default_factory=list)
    ref_min: np.ndarray | None = None
    ref_max: np.ndarray | None = None

    def __post_init__(self):
        self.names = list(self.names)
        n = len(self.names)
        if len(set(self.names)) != n:
            raise ValueError("feature names must be unique (basis vectors)")
        self.units = list(self.units) if self.units else [""] * n
        if len(self.units) != n:
            raise ValueError("units must align with names")
        if self.ref_min is None:
            self.ref_min = np.zeros(n)
        if self.ref_max is None:
            self.ref_max = np.ones(n)
        self.ref_min = np.asarray(self.ref_min, dtype=float)
        self.ref_max = np.asarray(self.ref_max, dtype=float)
        if self.ref_min.shape != (n,) or self.ref_max.shape != (n,):
            raise ValueError("ref_min/ref_max must have one entry per feature")

    # -- basic properties -------------------------------------------------
    @property
    def dimension(self) -> int:
        """N = dim(F)."""
        return len(self.names)

    def index_of(self, name: str) -> int:
        return self.names.index(name)

    # -- normalization ----------------------------------------------------
    def normalize(self, raw_values):
        """§12.2 — bring raw physical values into [0, 1] per feature."""
        return minmax_normalize(raw_values, self.ref_min, self.ref_max)

    def denormalize(self, z_values):
        return denormalize(z_values, self.ref_min, self.ref_max)

    def in_base_space(self, vector) -> np.ndarray:
        """Coerce ``vector`` to a length-N array in F."""
        v = np.asarray(vector, dtype=float)
        if v.shape != (self.dimension,):
            raise ValueError(f"vector must have shape ({self.dimension},)")
        return v

    # -- subspace helpers (§6.1) -------------------------------------------
    def subspace(self, feature_names) -> "FeatureSpace":
        """A named sub-basis of F — the practical form of a subspace of R^N."""
        idx = [self.index_of(n) for n in feature_names]
        return FeatureSpace(
            names=[self.names[i] for i in idx],
            units=[self.units[i] for i in idx],
            ref_min=self.ref_min[idx],
            ref_max=self.ref_max[idx],
        )

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"FeatureSpace(N={self.dimension})"
