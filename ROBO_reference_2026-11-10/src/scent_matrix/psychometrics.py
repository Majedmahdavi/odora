"""§12.3–§12.4 — Quantification sources: Likert / semantic differential and
the qualitative->numeric feature mapping table.

Source 2 of §12.3: psychophysical scales — a sample population rates a
correspondence (e.g. "blue <-> cool scent") 0..10; the mean (with std)
becomes a matrix entry.  §12.4: even fully qualitative concepts (calm,
energy, hospital trauma) become numeric rows in [0, 1] via the sanctioned
mapping table pattern.
"""

from __future__ import annotations

import numpy as np

__all__ = ["likert_mean", "semantic_differential", "QUALITATIVE_MAPPING", "qualitative_matrix"]


def likert_mean(scores, lo: float = 0.0, hi: float = 10.0) -> dict:
    """Mean of a 0..10 Likert sample normalized to [0, 1], with std (§12.3:
    "میانگین نمرات (با احتساب انحراف معیار) درایه ماتریس را می‌سازد")."""
    s = np.asarray(scores, dtype=float)
    if s.size == 0:
        raise ValueError("empty sample")
    return {
        "value": float((s.mean() - lo) / (hi - lo)),
        "std": float(s.std() / (hi - lo)),
        "n": int(s.size),
    }


def semantic_differential(anchor_neg: str, anchor_pos: str, scores, lo: float = 0.0, hi: float = 10.0) -> dict:
    """Semantic differential: two anchor words, sample ratings -> [0, 1]."""
    out = likert_mean(scores, lo, hi)
    out["anchors"] = (anchor_neg, anchor_pos)
    return out


# §12.4 — the doc's sanctioned sample table, verbatim
QUALITATIVE_MAPPING = {
    # concept:      {spicy, sweet, powdery}
    "calm":          {"spicy": 0.1, "sweet": 0.4, "powdery": 0.8},
    "energy":        {"spicy": 0.9, "sweet": 0.2, "powdery": 0.1},
    "hospital_trauma": {"spicy": 0.7, "sweet": 0.0, "powdery": 0.5},  # 0.7 metallic, 0.5 antiseptic
}
QUALITATIVE_MAPPING["hospital_trauma"]["_notes"] = {"spicy": "metallic", "powdery": "antiseptic"}


def qualitative_matrix(features: list[str], concepts: list[str] | None = None) -> np.ndarray:
    """Rows = concepts, columns = features; entries in [0, 1] — qualitative
    concepts enter the same A / M_Psi / M_S structures as everything else."""
    concepts = concepts or list(QUALITATIVE_MAPPING.keys())
    rows = []
    for c in concepts:
        entry = QUALITATIVE_MAPPING[c]
        rows.append([float(entry[f]) for f in features])
    M = np.array(rows)
    if np.any((M < 0) | (M > 1)):
        raise ValueError("qualitative mapping entries must stay in [0, 1]")
    return M


# ---------------------------------------------------------------------------
# instrument reliability gates (study protocol, plan doc 04 §2)
# ---------------------------------------------------------------------------

def cronbach_alpha(ratings) -> float | None:
    """Cronbach's alpha of an items-by-subjects rating matrix (rows=items).
    None when undefined (zero item variance)."""
    X = np.asarray(ratings, dtype=float)
    if X.ndim != 2 or X.shape[0] < 2:
        return None
    k, n = X.shape
    item_var = X.var(axis=1, ddof=1).sum()
    total_var = X.sum(axis=0).var(ddof=1)
    if total_var == 0:
        return None
    return float((k / (k - 1)) * (1 - item_var / total_var))


def test_retest_icc(ratings_t1, ratings_t2) -> float | None:
    """ICC(2,1) test-retest: each item-subject cell is a unit measured at two
    occasions (occasion = rater); two-way mixed, single measure, absolute
    agreement. Input: items-by-subjects matrices per occasion. None if the
    between-unit variance vanishes."""
    X1 = np.asarray(ratings_t1, dtype=float)
    X2 = np.asarray(ratings_t2, dtype=float)
    if X1.shape != X2.shape or X1.ndim != 2:
        raise ValueError("occasions must share the items-by-subjects shape")
    n = X1.size                                   # measured units
    diff = X2 - X1
    unit_m = (X1 + X2) / 2.0
    ss_units = 2 * ((unit_m - unit_m.mean()) ** 2).sum()
    ss_occ = n * ((X2.mean() - X1.mean()) ** 2) / 1.0
    ss_total = ((X1 - X1.mean()) ** 2).sum() + ((X2 - X2.mean()) ** 2).sum()
    ss_err = max(ss_total - ss_units - ss_occ, 0.0)
    ms_units = ss_units / max(n - 1, 1)
    ms_occ = ss_occ / 1.0
    ms_err = ss_err / max(n - 1, 1)
    denom = ms_units + ms_err + 2 * max(ms_occ - ms_err, 0.0) / max(n, 1)
    if denom == 0:
        return None
    return float((ms_units - ms_err) / denom)
