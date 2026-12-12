"""Real-data olfaction layer: Pyrfume -> perceptual basis P (paper §5 applied).

Data sources (fetched into ``data/external/pyrfume/``, all open):
- Leffingwell (via pyrfume): 3,523 molecules (SMILES) x 113 odor labels —
  the PRIMARY fit set for the perceptual basis.
- Keller-2016/DREAM (via pyrfume prediction_targets): 480 molecules x 22
  descriptors with crowd-averaged ratings — the VALIDATION set (real-data
  check of the H_mol linear-perception hypothesis).
- GoodScents (via pyrfume): 27k molecules with CIDs (secondary/later use).

Pipeline (all per the paper): SMILES --RDKit--> group membership Z (rows on
the simplex) ; labels --curated lexicon--> descriptor->accord map R ; OLS
P_hat = (Z^T Z)^{-1} Z^T Y R with the rank-Z=G identifiability gate ; rows
of P normalized to the simplex (linear closure) ; DREAM validation by
predicting molecules' accord intensities from groups and correlating with
the actual crowd ratings on the shared descriptors.
"""

from __future__ import annotations

import ast
import os

import numpy as np
import pandas as pd

from .perceptual_basis import PerceptualBasis, identifiability_report

__all__ = [
    "FUNCTIONAL_GROUPS_SMARTS",
    "DESCRIPTOR_TO_ACCORD",
    "compute_group_membership",
    "build_Y_leffingwell",
    "build_R_from_lexicon",
    "fit_perceptual_basis_from_pyrfume",
    "validate_on_dream",
]

# 16 standard chemical classes, SMARTS-matched by RDKit (documented, extendable)
FUNCTIONAL_GROUPS_SMARTS = {
    # mutually disjoint by construction (carbonyl classes separated by neighbor count)
    "alcohol": "[CX4][OX2H]",                      # aliphatic C-OH
    "phenol": "[OX2H][c]",                         # aromatic OH
    "aldehyde": "[CX3H1]=[OX1]",                   # -CHO (exactly one H on carbonyl C)
    "ketone": "[#6][CX3](=[OX1])[#6]",             # true ketone: two C neighbors
    "ester": "[CX3](=[OX1])[OX2][CX4]",            # C(=O)O-C (lactones folded in)
    "ether": "[CX4][OX2][CX4]",                    # C-O-C, both sp3 (excludes esters)
    "carboxylic_acid": "[CX3](=[OX1])[OX2H1]",
    "alkene": "[CX3]=[CX3]",                       # aliphatic C=C
    "aromatic_ring": "[a]",
    "aromatic_N": "[nX2]",                         # pyridine/pyrazine-type
    "nitro": "[NX3](=[OX1])=[OX1]",
    "amine": "[NX3;!$(N[C,S,P]=[O,N]);!$(N=[O,S])]",
    "sulfide_thiol": "[SX2]",
    "nitrile": "[CX2]#[NX1]",
    "alkane_chain": "[CX4H2][CX4H2][CX4H2]",       # propyl+ chain
    "macrocycle": "[r{11-}]",                      # macrocyclic musk/lactone skeletons
    "bicyclic": "[R2;r6;r5]",                      # fused/bridged ring systems (woody families)
}

#: curated lexicon: odor descriptor (lowercase) -> accord column of the engine's 24.
#: Unmapped descriptors are DROPPED and reported (never guessed silently).
DESCRIPTOR_TO_ACCORD = {
    # fruity family
    "fruity": "fruity", "tropical": "fruity", "berry": "fruity", "apple": "fruity",
    "pear": "fruity", "pineapple": "fruity", "banana": "fruity", "melon": "fruity",
    "grape": "fruity", "peach": "fruity", "apricot": "fruity", "cherry": "fruity",
    "strawberry": "fruity", "raspberry": "fruity", "currant": "fruity",
    "black currant": "fruity", "mango": "fruity", "grapefruit": "citrus",
    "fruit": "fruity",
    # citrus
    "citrus": "citrus", "orange": "citrus", "lemon": "citrus", "lime": "citrus",
    "bergamot": "citrus",
    # green / herbal
    "green": "green", "leafy": "green", "grass": "green", "herbal": "green",
    "galbanum": "green", "tea": "green", "mint": "fresh", "camphoreous": "fresh",
    # sweet / gourmand
    "sweet": "sweet", "honey": "sweet", "caramellic": "sweet", "syrupy": "sweet",
    "chocolate": "gourmand", "cocoa": "gourmand", "coffee": "gourmand",
    "bakery": "gourmand", "bread": "gourmand", "nutty": "gourmand",
    "hazelnut": "gourmand", "peanut": "gourmand", "almond": "gourmand",
    "rum": "gourmand", "cognac": "gourmand", "brandy": "gourmand",
    "winey": "gourmand", "whiskey": "gourmand", "beer": "gourmand",
    "alcoholic": "gourmand",
    # floral
    "floral": "floral", "rose": "floral", "jasmine": "floral", "lily": "floral",
    "geranium": "floral", "violet": "floral", "lavender": "floral",
    "muguet": "floral", "carnation": "floral", "hyacinth": "floral",
    "lilac": "floral", "orange blossom": "floral", "ylang": "floral",
    "chamomile": "floral", "flower": "floral",
    # woody
    "woody": "woody", "sandalwood": "woody", "cedar": "woody",
    "cedarwood": "woody", "oak": "woody", "patchouli": "woody",
    "vetiver": "woody", "wood": "woody", "pine": "woody",
    # spicy
    "spicy": "spicy", "cinnamon": "spicy", "clove": "spicy", "pepper": "spicy",
    "ginger": "spicy", "cardamom": "spicy", "nutmeg": "spicy",
    "coriander": "spicy", "cumin": "spicy", "caraway": "spicy",
    "allspice": "spicy", "anise": "spicy", "anisic": "spicy",
    "spices": "spicy",
    # fresh
    "fresh": "fresh", "cooling": "fresh", "clean": "fresh", "cold": "fresh",
    # powdery / resinous / amber / vanilla
    "powdery": "powdery", "balsamic": "resinous", "resin": "resinous",
    "resinous": "resinous", "incense": "resinous", "warm": "amber",
    "amber": "amber", "vanilla": "vanillic", "vanillin": "vanillic",
    # creamy
    "creamy": "creamy", "buttery": "creamy", "dairy": "creamy",
    "milky": "creamy", "coconut": "creamy",
    # smoky / leathery
    "smoky": "smoky", "burnt": "smoky", "roasted": "smoky", "tobacco": "smoky",
    "phenolic": "smoky", "leather": "leathery", "leathery": "leathery",
    # earthy / animal / musky
    "earthy": "earthy", "mushroom": "earthy", "musty": "earthy", "moldy": "earthy",
    "soil": "earthy", "decayed": "earthy",
    "animal": "animal", "fishy": "animal", "fish": "animal", "sweaty": "animal",
    "ammonia": "animal", "urinous": "animal", "civet": "animal",
    "castoreum": "animal", "musky": "musky", "musk": "musky",
    # aquatic / synthetic
    "aquatic": "aquatic", "watery": "aquatic", "marine": "aquatic",
    "ozone": "aquatic", "ocean": "aquatic",
    "chemical": "synthetic", "solvent": "synthetic", "ethereal": "synthetic",
    "pungent": "synthetic", "sharp": "synthetic", "medicinal": "synthetic",
}

#: engine's 24 accord columns (must match data_io.load_feature_space)
ACCORDS = [
    "sweet", "spicy", "floral", "woody", "fresh", "fruity", "citrus", "green",
    "powdery", "synthetic", "oriental", "gourmand", "creamy", "resinous",
    "aquatic", "smoky", "leathery", "earthy", "animal", "chypre", "fougere",
    "musky", "amber", "vanillic",
]


def compute_group_membership(smiles_list) -> tuple[np.ndarray, list[str], list[int]]:
    """SMILES -> Z (n x G binary presence), group names, indices of failed parses."""
    from rdkit import Chem
    from rdkit import RDLogger

    RDLogger.DisableLog("rdApp.*")
    pats = {g: Chem.MolFromSmarts(s) for g, s in FUNCTIONAL_GROUPS_SMARTS.items()}
    groups = list(pats)
    rows, bad = [], []
    for i, smi in enumerate(smiles_list):
        mol = Chem.MolFromSmiles(smi) if isinstance(smi, str) else None
        if mol is None:
            bad.append(i)
            rows.append(np.full(len(groups), np.nan))
            continue
        rows.append(np.array([1.0 if mol.HasSubstructMatch(p) else 0.0 for p in pats.values()]))
    Z = np.vstack(rows)
    return Z, groups, bad


def build_Y_leffingwell(data_dir: str) -> tuple[pd.DataFrame, np.ndarray, list[str]]:
    """Leffingwell table -> (frame with CID+SMILES, binary label matrix, label names)."""
    df = pd.read_csv(os.path.join(data_dir, "leffingwell_leffingwell_data.csv"))
    # the table carries SMILES itself; rename for uniformity downstream
    df = df.rename(columns={"smiles": "IsomericSMILES"})
    label_sets = [set(ast.literal_eval(s)) for s in df["odor_labels_filtered"]]
    labels = sorted(set().union(*label_sets))
    Y = np.zeros((len(df), len(labels)))
    for i, ls in enumerate(label_sets):
        for lab in ls:
            Y[i, labels.index(lab)] = 1.0
    return df.reset_index(drop=True), Y, labels


def build_R_from_lexicon(descriptors: list[str], accords=None) -> tuple[np.ndarray, dict]:
    """Descriptor list -> 0/1 map R (D x 24) via the curated lexicon; unmapped dropped."""
    accords = accords or ACCORDS
    R = np.zeros((len(descriptors), len(accords)))
    unmapped = []
    for d, desc in enumerate(descriptors):
        acc = DESCRIPTOR_TO_ACCORD.get(str(desc).lower())
        if acc is None:
            unmapped.append(desc)
        else:
            R[d, accords.index(acc)] = 1.0
    return R, {"unmapped_descriptors": unmapped, "n_mapped": len(descriptors) - len(unmapped)}


def _prune_dependent_columns(Z: np.ndarray, groups: list[str]):
    """Greedy QR-selection of a maximal linearly-independent column subset —
    empirical chemical co-occurrence can still make columns dependent (e.g.
    alkane_chain present wherever ester is); drop and report, never guess."""
    kept: list[int] = []
    for j in range(Z.shape[1]):
        trial = Z[:, kept + [j]]
        if np.linalg.matrix_rank(trial, tol=1e-10) > len(kept):
            kept.append(j)
    dropped = [g for j, g in enumerate(groups) if j not in kept]
    return Z[:, kept], [groups[j] for j in kept], dropped


def fit_perceptual_basis_from_pyrfume(data_dir: str, min_group_count: int = 0):
    """Fit the REAL perceptual basis: P_hat = (Z^T Z)^{-1} Z^T Y R (paper §5.1),
    rows normalized to the simplex (linear closure, §5.2). Returns
    (basis, report) or raises with the identifiability diagnosis.
    """
    df, Y, labels = build_Y_leffingwell(data_dir)
    smiles = df["IsomericSMILES"].tolist()
    Z, groups, bad = compute_group_membership(smiles)
    keep = [i for i in range(len(df)) if i not in set(bad)]
    if bad:
        df, Y, Z = df.iloc[keep].reset_index(drop=True), Y[keep], Z[keep]
    R, lex_info = build_R_from_lexicon(labels)
    # drop all-zero label columns (descriptors never mapped or never present)
    used_desc = R.any(axis=1)
    Y, R = Y[:, used_desc], R[used_desc]
    # row-normalize Z to the simplex (fractional group membership); zero rows -> uniform
    Z, groups, dropped = _prune_dependent_columns(Z, groups)
    Zn = Z.copy()
    sums = Zn.sum(axis=1, keepdims=True)
    zero = sums[:, 0] == 0
    Zn[zero] = 1.0 / Zn.shape[1]
    Zn[~zero] = Zn[~zero] / sums[~zero]
    rep = identifiability_report(Zn)
    if not rep["full_rank"]:
        raise ValueError(f"P not identifiable: rank Z = {rep['rank']} < G = {rep['G']}")
    basis = PerceptualBasis.from_molecule_data(Zn, Y, R, normalize=True, method="nnls")
    # accord coverage: which accord columns received any label mass
    accord_mass = (Y @ R).sum(axis=0)
    covered = [ACCORDS[j] for j in np.where(accord_mass > 0)[0]]
    report = {
        "n_molecules": int(len(df)),
        "n_groups": len(groups),
        "dropped_dependent_groups": dropped,
        "identifiability": rep,
        "lexicon": lex_info,
        "covered_accords": covered,
        "uncovered_accords": [a for a in ACCORDS if a not in covered],
        "groups": groups,
    }
    return basis, report


def validate_on_dream(basis: PerceptualBasis, data_dir: str, fit_groups: list[str] | None = None):
    """Real-data H_mol check: predict DREAM molecules' accord intensities from
    their groups via P, and correlate with the crowd-averaged ratings on the
    shared descriptors. Returns per-descriptor Pearson r and ranks."""
    k = pd.read_csv(os.path.join(data_dir, "prediction_keller_2016.csv"))
    mol = pd.read_csv(os.path.join(data_dir, "keller_2016_molecules.csv"))
    smi_col = next(c for c in ("CanonicalSMILES", "IsomericSMILES", "SMILES", "smiles") if c in mol.columns)
    smi_by_cid = dict(zip(mol["CID"], mol[smi_col]))
    k = k[k.CID.isin(smi_by_cid)]
    descriptors = sorted(k.Descriptor.unique())
    # group membership for the DREAM molecules, restricted to the group
    # basis the P was fitted on (fit prunes dependent columns)
    cids = k.CID.unique().tolist()
    smiles = [smi_by_cid.get(c) for c in cids]
    Z, groups, bad = compute_group_membership(smiles)
    if fit_groups is not None:
        Z = Z[:, [groups.index(g) for g in fit_groups]]
        groups = list(fit_groups)
    Zn = Z.copy()
    sums = Zn.sum(axis=1, keepdims=True)
    zero = sums[:, 0] == 0
    Zn[zero] = 1.0 / Zn.shape[1]
    Zn[~zero] = Zn[~zero] / sums[~zero]
    prof = Zn @ basis.P                     # predicted accord intensities (n x 24)
    accords = ACCORDS
    rating = k.pivot_table(index="CID", columns="Descriptor", values="Ave Rating")
    rating = rating.reindex(cids)
    results = {}
    for d in descriptors:
        acc = DESCRIPTOR_TO_ACCORD.get(d.lower())
        if acc is None or acc not in accords:
            continue
        x, y = prof[:, accords.index(acc)], rating[d].to_numpy(float)
        m = np.isfinite(x) & np.isfinite(y)
        if m.sum() < 30 or np.std(x[m]) == 0 or np.std(y[m]) == 0:
            continue
        r = float(np.corrcoef(x[m], y[m])[0, 1])
        results[d] = {"accord": acc, "pearson_r": r, "n": int(m.sum())}
    return dict(sorted(results.items(), key=lambda kv: -kv[1]["pearson_r"]))
