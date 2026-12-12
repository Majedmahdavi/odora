"""The perceptual basis P: compositions -> accord intensities (paper §5).

Chemistry-first core: P in R^{G x 24} maps a functional-group composition x
to the accord profile x^T P of a *virtual* perfume.  Implements the full
INJ-7 machinery: identifiability (rank Z = G; column-wise x in row(Z)),
simplex closure (rows of P normalized to the simplex make closure LINEAR),
the validation error bound with a noisy proxy, the EU-26 allergen safety
polyhedron (exact iff B = C H; conservative inner approximation for
single-molecule allergens), sample-size laws (n >= sigma^2 G / eta^2, with
heteroscedastic Loewner bounds), partial-R identifiability, and the
chemistry-first recommendation (optimize the composition; existing perfumes
are similarity anchors only).
"""

from __future__ import annotations

import numpy as np
from scipy import optimize

__all__ = [
    "PerceptualBasis",
    "VirtualCatalog",
    "required_molecules",
    "partial_R_identifiability",
]


def required_molecules(G: int, sigma: float, eta: float) -> int:
    """n >= sigma^2 G / eta^2 — necessary, and sufficient under a balanced
    design Z^T Z = (n/G) I (paper Thm 5.5)."""
    if eta <= 0:
        raise ValueError("eta must be positive")
    return int(np.ceil(sigma**2 * G / eta**2))


def partial_R_identifiability(R_known_mask) -> dict:
    """Which accord columns stay identifiable when the descriptor->accord map
    is only partially known: a column with a fully unknown/zero map column
    carries no identified information (paper §5, session-4 (f))."""
    mask = np.asarray(R_known_mask, dtype=float)
    known = mask != 0
    return {
        "identifiable_columns": np.where(known.any(axis=0))[0].tolist(),
        "lost_columns": np.where(~known.any(axis=0))[0].tolist(),
    }


class PerceptualBasis:
    """P in R^{G x m} with rows normalized to the simplex (linear closure)."""

    def __init__(self, P: np.ndarray, normalize: bool = True):
        P = np.asarray(P, dtype=float)
        if P.ndim != 2:
            raise ValueError("P must be 2-D (groups x accords)")
        if np.any(P < -1e-12):
            raise ValueError("P must be entrywise non-negative before normalization")
        P = np.clip(P, 0.0, None)
        self.raw = P
        if normalize:
            row_sums = P.sum(axis=1, keepdims=True)
            row_sums[row_sums == 0] = 1.0
            P = P / row_sums                      # P 1 = 1  =>  linear closure
        self.P = P

    # -- construction from molecule data (Y = Z Q + noise, P = Q R) ----------
    @classmethod
    def from_molecule_data(cls, Z, Y, R, normalize: bool = True, method: str = "ols") -> "PerceptualBasis":
        """P_hat = (Z^T Z)^{-1} Z^T Y R  (paper Thm 5.1(iii)); requires
        rank Z = G — checked and raised otherwise (identifiability).

        ``method="nnls"`` solves the non-negative least squares instead: on
        real perception data the unconstrained OLS yields negative group
        weights (suppression among correlated groups), while the physical
        semantics of P require group contributions >= 0; NNLS is the
        sign-constrained estimator of the same model.
        """
        Z = np.asarray(Z, dtype=float)
        Y = np.asarray(Y, dtype=float)
        R = np.asarray(R, dtype=float)
        report = identifiability_report(Z)
        if not report["full_rank"]:
            raise ValueError(
                f"P not identifiable: rank Z = {report['rank']} < G = {report['G']} "
                f"(need n >= G molecules with linearly independent group profiles)"
            )
        if method == "ols":
            Q_hat = np.linalg.solve(Z.T @ Z, Z.T @ Y)
        elif method == "nnls":
            from scipy.optimize import nnls

            Q_hat = np.column_stack([nnls(Z, Y[:, j])[0] for j in range(Y.shape[1])])
        else:
            raise ValueError("method must be 'ols' or 'nnls'")
        return cls(Q_hat @ R, normalize=normalize)

    # -- virtual perfumes ------------------------------------------------------
    def profile(self, x) -> np.ndarray:
        """x^T P: the accord vector of composition x (in the simplex when
        x is in the simplex — linear closure, paper Thm 5.2)."""
        x = np.asarray(x, dtype=float).ravel()
        return x @ self.P

    def closure_residual(self, x) -> float:
        """Distance of the profile from the accord simplex (0 under closure)."""
        v = self.profile(x)
        return float(abs(v.sum() - 1.0) + max(0.0, -v.min()) * 2)

    # -- validation bound (paper Thm 5.3) ---------------------------------------
    def validation_bound(self, E_norm: float, Delta_norm: float, X_tilde) -> float:
        """||P_hat - P||_F <= (||E||_F + ||Delta||_2 ||P||_F) / sigma_min(X_tilde)."""
        X_tilde = np.asarray(X_tilde, dtype=float)
        s = np.linalg.svd(X_tilde, compute_uv=False)
        sigma_min = float(s.min())
        if sigma_min <= 0:
            raise ValueError("proxy design must have full column rank")
        return float((E_norm + Delta_norm * np.linalg.norm(self.P, "fro")) / sigma_min)


def identifiability_report(Z) -> dict:
    Z = np.asarray(Z, dtype=float)
    G = Z.shape[1]
    rank = int(np.linalg.matrix_rank(Z))
    return {
        "n": int(Z.shape[0]),
        "G": int(G),
        "rank": rank,
        "full_rank": rank == G,
        "enough_molecules": Z.shape[0] >= G,
    }


class VirtualCatalog:
    """Chemistry-first recommendation: compositions first, catalog anchors second."""

    def __init__(self, basis: PerceptualBasis, catalog_A=None, catalog_names=None):
        self.basis = basis
        self.catalog_A = None if catalog_A is None else np.asarray(catalog_A, dtype=float)
        self.catalog_names = catalog_names

    # -- safety polyhedron (paper Thm 5.4) --------------------------------------
    @staticmethod
    def allergen_constraints(H, B, limits, delta: float = 1.0):
        """Push the molecule-level safe set {w >= 0, 1^T w = 1, delta B w <=
        limits} into group coordinates x = H w.  The exact linear form
        (delta C x <= limits) exists iff B = C H for some C; then
        C = B H^+ (least squares, unique on row(H)) and we verify the
        consistency B ≈ C H — otherwise the polyhedron is reported as
        non-exact (use conservative_group_caps instead)."""
        H = np.asarray(H, dtype=float)
        B = np.asarray(B, dtype=float)
        limits = np.asarray(limits, dtype=float).ravel()
        C = B @ np.linalg.pinv(H)
        exact = bool(np.allclose(C @ H, B, atol=1e-8))
        return (delta * C, limits, {"exact": exact})

    @staticmethod
    def conservative_group_caps(allergen_group: dict[int, int], limits) -> dict[int, float]:
        """Single-molecule allergens inside a group: cap the group coordinate."""
        limits = np.asarray(limits, dtype=float).ravel()
        caps: dict[int, float] = {}
        for a, g in allergen_group.items():
            caps[g] = min(caps.get(g, np.inf), float(limits[a]))
        return caps

    # -- composition recommendation ----------------------------------------------
    def recommend_composition(self, need, allergen_caps: dict[int, float] | None = None,
                              delta: float = 1.0):
        """argmax_{x in simplex} <need, x^T P>  under optional group caps
        delta * x_g <= cap_g (the polyhedron of Thm 5.4 in group coordinates).

        Returns the optimal composition and its virtual profile.
        """
        need = np.asarray(need, dtype=float).ravel()
        G = self.basis.P.shape[0]
        P = self.basis.P
        if allergen_caps:
            gs = np.array(sorted(allergen_caps))
            caps = np.array([allergen_caps[g] for g in gs])
            cons = [
                {"type": "eq", "fun": lambda x: x.sum() - 1.0},
                {"type": "ineq", "fun": lambda x, gs=gs, caps=caps, d=delta: caps - d * x[gs]},
            ]
        else:
            cons = [{"type": "eq", "fun": lambda x: x.sum() - 1.0}]
        res = optimize.minimize(
            lambda x: -float(need @ (x @ P)),
            x0=np.full(G, 1.0 / G), bounds=[(0.0, 1.0)] * G,
            constraints=cons, method="SLSQP",
        )
        if not res.success and allergen_caps is None:
            # unconstrained problem is a simplex-LP: fall back to the exact vertex
            x = np.zeros(G)
            x[int(np.argmax(P @ need))] = 1.0
            return x, x @ P
        x = np.clip(res.x, 0.0, None)
        x = x / x.sum()
        return x, x @ P

    def nearest_catalog_anchors(self, virtual_profile, top: int = 5):
        """The existing catalog demoted to similarity anchors (cosine)."""
        if self.catalog_A is None:
            raise ValueError("no catalog provided")
        v = np.asarray(virtual_profile, dtype=float).ravel()
        Anorm = np.linalg.norm(self.catalog_A, axis=1)
        dots = self.catalog_A @ v
        vn = np.linalg.norm(v)
        sims = np.divide(dots, Anorm * vn, out=np.zeros_like(dots), where=Anorm * vn > 0)
        order = np.argsort(-sims)[:top]
        out = []
        for i in order:
            name = self.catalog_names[int(i)] if self.catalog_names else f"perfume_{i + 1}"
            out.append({"index": int(i), "name": name, "cosine": float(sims[i])})
        return out
