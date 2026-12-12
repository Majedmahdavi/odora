"""§9 — Independence vs correlation: coupling maps and the block-diagonal
F_total.

§9.1: independent variables sit in orthogonal subspaces (V_Total =
V_Physical ⊕ V_Psychological); the real challenge is *inside* V_Physical
where T_e (ambient) and T_b (body) correlate.  §9.2: the coupling map —
one-way W_int = [[1, 0], [alpha, 1]], two-way B_Phys = [[1, alpha],
[beta, 1]] (reference example alpha = 0.5: [40, 37] -> [40, 57]).  §9.3:
F_total = diag(B_Phys, B_Psych, B_Gen) — the golden rule: *independence
between blocks is guaranteed by zero blocks; correlation inside blocks is
modeled by the off-diagonal entries*.  §9.4: Final Score = L (F_total x);
the grand scheme S = A (F_total x).  §9.5: adding genetics only appends a
block.  §9.6: ML correspondence — coupled part <-> small fully-connected
layer, independent part <-> masking layer, the whole <-> attention/gating.
"""

from __future__ import annotations

import numpy as np

__all__ = [
    "CouplingMap",
    "PhysicalBlock",
    "PsychologicalBlock",
    "GeneticBlock",
    "FTotal",
    "grand_scheme",
]


class CouplingMap:
    """§9.2 — W_int / B_Phys acting on x_phys = [T_e, T_b]^T."""

    def __init__(self, alpha: float, beta: float = 0.0):
        self.alpha = float(alpha)
        self.beta = float(beta)

    @property
    def one_way(self) -> np.ndarray:
        """W_int = [[1, 0], [alpha, 1]] — ambient temperature leaks into
        effective body temperature only."""
        return np.array([[1.0, 0.0], [self.alpha, 1.0]])

    @property
    def two_way(self) -> np.ndarray:
        """B_Phys = [[1, alpha], [beta, 1]] — mutual leakage."""
        return np.array([[1.0, self.alpha], [self.beta, 1.0]])

    def __call__(self, x_phys, two_way: bool = True) -> np.ndarray:
        M = self.two_way if two_way else self.one_way
        x = np.asarray(x_phys, dtype=float).ravel()
        if x.size != 2:
            raise ValueError("x_phys must be [T_e, T_b]")
        return M @ x

    # reference example of §9.2
    @staticmethod
    def reference_example() -> dict:
        """alpha = 0.5, input [T_env=40, T_body=37] -> [40, 57]: the
        *effective* body temperature in a warm environment is far above the
        raw reading."""
        cm = CouplingMap(alpha=0.5)
        y = cm(np.array([40.0, 37.0]), two_way=False)
        return {"W_int": cm.one_way, "x": np.array([40.0, 37.0]), "y_phys": y}


class PhysicalBlock:
    """The physical diagonal block of F_total (one class per block — the
    Code-Lead modularity mandate of §12.5)."""

    def __init__(self, alpha: float, beta: float):
        self.coupling = CouplingMap(alpha, beta)

    def matrix(self) -> np.ndarray:
        return self.coupling.two_way


class PsychologicalBlock:
    """The psychological block — trauma stays isolated (its internal model
    here is diagonal by default; the Hadamard mask is applied at layer 2)."""

    def __init__(self, diag=None):
        self.diag = diag

    def matrix(self) -> np.ndarray:
        if self.diag is None:
            raise ValueError("psychological block needs its diagonal model (trauma weights)")
        return np.diag(np.asarray(self.diag, dtype=float).ravel())


class GeneticBlock:
    """§9.5 / part 2 §13.1 — the future genetics block slot.  Adding genetics
    appends *only* this block to F_total's diagonal; nothing else changes."""

    def __init__(self, diag=None):
        self.diag = diag

    def matrix(self) -> np.ndarray:
        if self.diag is None:
            raise ValueError("genetic block needs its diagonal model (sensitivity weights)")
        return np.diag(np.asarray(self.diag, dtype=float).ravel())


class FTotal:
    """§9.3 — F_total = diag(B_Phys, B_Psych, B_Gen): total feature matrix.

    Zero blocks off the diagonal are the *mathematical guarantee* of
    subspace independence; alpha/beta inside blocks model the correlations.
    """

    def __init__(self, b_phys: PhysicalBlock, b_psych: PsychologicalBlock, b_gen: GeneticBlock | None = None):
        self.b_phys = b_phys
        self.b_psych = b_psych
        self.b_gen = b_gen

    def matrix(self) -> np.ndarray:
        blocks = [self.b_phys.matrix(), self.b_psych.matrix()]
        if self.b_gen is not None:
            blocks.append(self.b_gen.matrix())
        return np.block(
            [
                [blocks[i] if i == j else np.zeros((blocks[i].shape[0], blocks[j].shape[0])) for j in range(len(blocks))]
                for i in range(len(blocks))
            ]
        )

    def _blocks(self) -> list:
        """Ordered diagonal blocks (physical, psychological, [genetic])."""
        blocks = [self.b_phys, self.b_psych]
        if self.b_gen is not None:
            blocks.append(self.b_gen)
        return blocks

    def __call__(self, x_user) -> np.ndarray:
        """t = F_total x — the preprocessed context vector (§14 step 4)."""
        M = self.matrix()
        x = np.asarray(x_user, dtype=float).ravel()
        if x.size != M.shape[1]:
            raise ValueError(f"x_user has {x.size} entries, F_total expects {M.shape[1]}")
        return M @ x

    def block_structure_isolation_check(self) -> bool:
        """Verify the golden rule structurally: off-diagonal blocks are zero."""
        M = self.matrix()
        n = 0
        for B in ([self.b_phys, self.b_psych] + ([self.b_gen] if self.b_gen else [])):
            size = B.matrix().shape[0]
            if np.any(M[n : n + size, :n] != 0) or np.any(M[n : n + size, n + size :] != 0):
                return False
            n += size
        return True


def grand_scheme(A, F: FTotal, L_final: np.ndarray, x) -> dict:
    """§9.4 — Final Score = L x (F_total x) and the boxed grand scheme
    S = A x (F_total x)."""
    A = np.asarray(A, dtype=float)
    L_final = np.asarray(L_final, dtype=float)
    t = F(x)
    final_score = L_final @ t
    S = A @ final_score
    return {"t": t, "final_score": final_score, "S": S}
