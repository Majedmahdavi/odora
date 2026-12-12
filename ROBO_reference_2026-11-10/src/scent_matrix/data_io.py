"""Connect the engine to the REAL datasets in ``E:\\ROBO\\data``.

Loaders per the DS schemas (docs/03_DATA_REQUIREMENTS.md) and one assembler
that builds a fully data-driven ``OperatorChain``:

- DS-A2  -> FeatureSpace (24 active accord features, reference ranges)
- DS-A3  -> FeatureMatrix A (39,987 perfumes x 24 features, real Parfumo data)
- DS-A1  -> perfume names joined onto A's rows
- DS-A5/B2 -> the temperature operator calibrated by REAL physics: per
  note-class Clausius-Clapeyron parameters E/R = ln(101325/P25)/(1/T0 - 1/Tbp)
  from PubChem boiling points + vapor pressures; c_j(T) = exp(-(E/R)(1/T - 1/T0))
  sampled at anchor temperatures for the piecewise-exponential operator.
- DS-E2  -> PsychologicalMask seed (trauma suppressions, alias-mapped onto
  accord features; unmapped entries are reported, never guessed silently)
- DS-G1  -> real Tehran weather (Open-Meteo/ERA5) as the context temperature
- DS-H1  -> the 25 EU-regulated allergens (constraint vocabulary)
- DS-D3  -> biological reference values (skin pH etc.) for the h vector

Everything carries provenance in the CSVs themselves; the loaders only
project the columns the engine consumes.
"""

from __future__ import annotations

import os

import numpy as np
import pandas as pd

from .context import PhysicalOperator, PsychologicalMask
from .coupling import FTotal, PhysicalBlock, PsychologicalBlock
from .feature_matrix import FeatureMatrix
from .pipeline import OperatorChain
from .robustness import Normalizer
from .spaces import FeatureSpace
from .temperature import ExponentialEvaporation

__all__ = [
    "load_feature_space",
    "load_matrix_a",
    "load_evaporation_physics",
    "load_trauma_mask",
    "load_weather",
    "load_allergens",
    "load_bio_references",
    "load_crossmodal_seeds",
    "build_real_engine",
    "ACCORD_NOTE_CLASS",
]

T_REF_K = 298.15  # 25 C in Kelvin
P_ATM_PA = 101325.0
ANCHOR_TEMPS_C = (5.0, 25.0, 40.0)

# Curated perfumery-standard molecule -> note-class assignments (the dataset's
# BP-threshold heuristic mislabels classic top notes such as limonene as
# "heart", which collapses the class physics; these assignments are the
# standard perfumery roles, each backed by the molecule's real PubChem row).
MOLECULE_NOTE_CLASS = {
    "limonene": "top", "eucalyptol": "top",
    "linalool": "heart", "linalyl acetate": "heart", "geraniol": "heart",
    "citronellol": "heart", "alpha-terpineol": "heart", "menthol": "heart",
    "phenylethyl alcohol": "heart", "benzyl acetate": "heart",
    "vanillin": "base", "coumarin": "base", "eugenol": "base",
    "beta-ionone": "base", "heliotropin": "base", "cinnamaldehyde": "base",
    "ethyl maltol": "base",
}

# heuristic accord -> note-class volatility mapping (documented, replaceable):
# top notes are the most volatile accords, base notes the least.
ACCORD_NOTE_CLASS = {
    "citrus": "top", "fresh": "top", "green": "top", "aquatic": "top",
    "floral": "heart", "fruity": "heart", "spicy": "heart", "sweet": "heart",
    "powdery": "heart", "aromatic": "heart",
    "woody": "base", "amber": "base", "musky": "base", "vanillic": "base",
    "leathery": "base", "animal": "base", "resinous": "base", "smoky": "base",
    "earthy": "base", "creamy": "base", "gourmand": "base", "oriental": "base",
    "chypre": "base", "fougere": "base", "synthetic": "base",
}

# DS-E2 vocabulary -> accord aliases (explicit, flagged heuristic)
TRAUMA_FEATURE_ALIASES = {
    "cold_aromatic": "fresh",
    "soapy": "fresh",
    "metallic": "synthetic",
    "antiseptic": "synthetic",
}


def _read(data_dir: str, name: str) -> pd.DataFrame:
    path = os.path.join(data_dir, name)
    df = pd.read_csv(path)
    df.columns = [c.strip().lstrip("\ufeff") for c in df.columns]
    return df


def load_feature_space(data_dir: str) -> FeatureSpace:
    """DS-A2: the active feature dictionary defines the basis of R^N."""
    df = _read(data_dir, "ds_a2_features.csv")
    active = df[df["status"].astype(str).str.startswith("active")].reset_index(drop=True)
    return FeatureSpace(
        names=active["name_en"].astype(str).tolist(),
        units=active["unit_before_norm"].astype(str).tolist(),
        ref_min=active["min_ref"].to_numpy(float),
        ref_max=active["max_ref"].to_numpy(float),
    )


def load_matrix_a(data_dir: str, max_perfumes: int | None = None,
                  random_state: int = 0) -> FeatureMatrix:
    """DS-A3 (wide) + DS-A1 names -> the real catalog matrix A."""
    wide = _read(data_dir, "ds_a3_matrix_A_wide.csv")
    catalog = _read(data_dir, "ds_a1_catalog.csv")[["perfume_id", "name_en", "brand"]]
    merged = wide.merge(catalog, on="perfume_id", how="left")
    feature_cols = [c for c in wide.columns if c != "perfume_id"]
    if max_perfumes is not None and max_perfumes < len(merged):
        merged = merged.sample(n=max_perfumes, random_state=random_state).reset_index(drop=True)
    names = [
        (str(r.name_en) if pd.notna(r.name_en) and str(r.name_en).strip() else f"perfume_{int(r.perfume_id)}")
        + (" — " + str(r.brand) if pd.notna(r.brand) and str(r.brand).strip() else "")
        for r in merged.itertuples()
    ]
    A = merged[feature_cols].to_numpy(float)
    A = np.nan_to_num(A, nan=0.0)  # missing accord entries stay absent (0), per the long store's NULL policy the *wide* view is a denoised projection
    return FeatureMatrix(A, perfume_names=names, feature_names=feature_cols)


def load_evaporation_physics(data_dir: str, feature_names: list[str]) -> tuple[ExponentialEvaporation, np.ndarray, dict]:
    """DS-A5/B2 -> per-feature evaporation calibrated by real PubChem physics.

    E/R per note class via **Trouton's rule** from real boiling points
    (ΔH_vap ≈ 88 J/mol/K  ⇒  E/R = 10.586 · T_boil[K]) — the vapor-pressure
    column mixes experimental and computed values with orders-of-magnitude
    spread (flagged by the data audit), so it is used only as a cross-check.
    Class membership uses curated perfumery-standard roles (MOLECULE_NOTE_CLASS).
    The operator is c_j(T) = P_j(T)/P_j(T0) = exp(-(E/R)_j (1/T_K - 1/T0)),
    sampled at the anchor temperatures.  Returns (model, k_vector, report).
    """
    df = _read(data_dir, "ds_a5_volatility_classes.csv")
    df = df.dropna(subset=["boiling_point_c"]).copy()
    df["ER"] = 10.586 * (df.boiling_point_c + 273.15)              # Trouton
    df["class"] = df.molecule.map(MOLECULE_NOTE_CLASS)
    used = df[df["class"].notna()]
    class_er = used.groupby("class")["ER"].median().to_dict()
    # cross-check: VP-based estimate where the (noisy) VP data exists
    vp = df.dropna(subset=["vapor_pressure_25c_pa"])
    vp = vp[vp["class"].notna()].copy()
    if len(vp):
        vp["ER_vp"] = np.log(P_ATM_PA / vp.vapor_pressure_25c_pa) / (
            1.0 / T_REF_K - 1.0 / (vp.boiling_point_c + 273.15)
        )
        vp_crosscheck = vp.groupby("class")["ER_vp"].median().round(0).to_dict()
    else:
        vp_crosscheck = {}
    fallback_er = class_er.get("heart")
    missing_classes = sorted({ACCORD_NOTE_CLASS.get(f, "heart") for f in feature_names} - set(class_er))

    def er_for(feature: str) -> float:
        cls = ACCORD_NOTE_CLASS.get(feature, "heart")
        return float(class_er.get(cls, fallback_er))

    def c_at(T_c: float, er: float) -> float:
        T = T_c + 273.15
        return float(np.exp(-er * (1.0 / T - 1.0 / T_REF_K)))

    anchors_c = np.stack([
        np.array([c_at(T, er_for(f)) for f in feature_names])
        for T in ANCHOR_TEMPS_C
    ])
    model = ExponentialEvaporation(np.array(ANCHOR_TEMPS_C), anchors_c)
    k = np.array([er_for(f) / T_REF_K**2 for f in feature_names])
    report = {
        "method": "trouton_bp",
        "class_E_over_R": {cls: float(er) for cls, er in class_er.items()},
        "vp_crosscheck_E_over_R": {cls: float(v) for cls, v in vp_crosscheck.items()},
        "n_molecules_used": int(len(used)),
        "classes_without_data_fallback_heart": missing_classes,
        "unmapped_features": [f for f in feature_names if f not in ACCORD_NOTE_CLASS],
    }
    return model, k, report


def load_trauma_mask(data_dir: str, feature_names: list[str]) -> tuple[PsychologicalMask, list]:
    """DS-E2 seed -> PsychologicalMask; alias-mapped, unmapped rows reported."""
    df = _read(data_dir, "ds_e2_trauma_mask_seed.csv")
    suppress: dict[str, float] = {}
    unmapped: list[str] = []
    for r in df.itertuples():
        feat = str(r.feature)
        target = feat if feat in feature_names else TRAUMA_FEATURE_ALIASES.get(feat)
        if target is None:
            unmapped.append(feat)
        else:
            w = float(r.mask_weight)
            # strongest suppression wins if several rows alias onto one feature
            suppress[target] = min(suppress.get(target, 1.0), w)
    return PsychologicalMask.from_trauma_profile(feature_names, suppress), unmapped


def load_weather(data_dir: str) -> dict:
    """DS-G1: real hourly Tehran weather (ERA5)."""
    df = _read(data_dir, "ds_g1_weather_sample.csv")
    latest = df.iloc[-1]
    return {
        "t_env_c": float(latest.t_env_c),
        "humidity_pct": float(latest.humidity_pct),
        "timestamp": str(latest.timestamp_utc),
        "mean_t_env_c": float(df.t_env_c.mean()),
        "min_t_env_c": float(df.t_env_c.min()),
        "max_t_env_c": float(df.t_env_c.max()),
        "n_hours": int(len(df)),
        "city": str(latest.location_city),
    }


def load_allergens(data_dir: str) -> list[str]:
    """DS-H1: the EU-regulated fragrance allergen vocabulary."""
    return _read(data_dir, "ds_h1_allergen_list.csv")["allergen_name"].astype(str).tolist()


def load_bio_references(data_dir: str) -> dict:
    """DS-D3: literature reference values for the biological state vector."""
    df = _read(data_dir, "ds_d3_bio_reference_values.csv")
    out = {}
    for r in df.itertuples():
        out.setdefault(str(r.bio_param), {"mean": float(r.value)})
        if pd.notna(getattr(r, "sd", np.nan)):
            out[str(r.bio_param)]["sd"] = float(r.sd)
    return out


def load_crossmodal_seeds(data_dir: str, feature_names: list[str]) -> tuple[np.ndarray, list]:
    """DS-C4: M_S seed weights (sign priors); returns an N x 2 matrix
    (columns: audio_pitch, color_hue_red) and the unmapped row features."""
    df = _read(data_dir, "ds_c4_ms_matrix_registry.csv")
    dims = ["audio_pitch", "color_hue_red"]
    M = np.zeros((len(feature_names), len(dims)))
    unmapped: list[str] = []
    for r in df.itertuples():
        row_feat = str(r.row_feature)
        w = getattr(r, "weight", None)
        if w is None or not np.isfinite(float(w)):
            continue                       # direction priors only: skip blank rows
        if row_feat in feature_names and str(r.col_stimulus_dim) in dims:
            M[feature_names.index(row_feat), dims.index(str(r.col_stimulus_dim))] = float(w)
        elif row_feat not in feature_names:
            unmapped.append(row_feat)
    return M, sorted(set(unmapped))


def build_real_engine(data_dir: str, max_perfumes: int | None = None,
                      apply_trauma_seed: bool = True) -> dict:
    """Assemble the full data-driven engine (OperatorChain + context)."""
    space = load_feature_space(data_dir)
    fm = load_matrix_a(data_dir, max_perfumes=max_perfumes)
    # align A's columns to the feature-space order (they come from the same A2)
    order = [fm.feature_names.index(n) for n in space.names]
    A = fm.data[:, order]

    evap, k, phys_report = load_evaporation_physics(data_dir, space.names)
    mask, unmapped_trauma = ([PsychologicalMask(np.ones(len(space.names))), []]
                             if not apply_trauma_seed
                             else load_trauma_mask(data_dir, space.names))

    chain = OperatorChain(
        A=A,
        feature_names=space.names,
        perfume_names=fm.perfume_names,
        F_total=FTotal(
            b_phys=PhysicalBlock(alpha=0.5, beta=0.2),
            b_psych=PsychologicalBlock(diag=np.ones(len(space.names))),
        ),
        phys=PhysicalOperator(k=k, synergy=0.15),
        mask=mask,
        need_normalizer=Normalizer(space.ref_min, space.ref_max),
        context_normalizer=Normalizer(np.zeros(2 + len(space.names)), np.ones(2 + len(space.names))),
        evaporation=evap,
        temperature_mode="perceived",
    )
    return {
        "chain": chain,
        "feature_space": space,
        "matrix": fm,
        "physics_report": phys_report,
        "unmapped_trauma_features": unmapped_trauma,
        "weather": load_weather(data_dir),
        "allergens": load_allergens(data_dir),
        "bio_references": load_bio_references(data_dir),
    }
