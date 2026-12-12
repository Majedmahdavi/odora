"""Real-data integration — loaders and the assembled engine."""

import os

import numpy as np
import pytest

from scent_matrix.data_io import (
    ACCORD_NOTE_CLASS,
    build_real_engine,
    load_allergens,
    load_bio_references,
    load_crossmodal_seeds,
    load_evaporation_physics,
    load_feature_space,
    load_matrix_a,
    load_trauma_mask,
    load_weather,
)
from scent_matrix.spectral import SpectralEngine

DATA = os.path.join(os.path.dirname(__file__), "..", "data")


@pytest.fixture(scope="module")
def space():
    return load_feature_space(DATA)


@pytest.fixture(scope="module")
def engine():
    return build_real_engine(DATA)


def test_feature_space_24_active_features(space):
    assert space.dimension == 24
    assert "woody" in space.names and "citrus" in space.names
    assert np.all(space.ref_max > space.ref_min)


def test_matrix_a_real_catalog():
    fm = load_matrix_a(DATA, max_perfumes=2000, random_state=1)
    assert fm.data.shape == (2000, 24)
    assert fm.check_normalized()
    assert set(fm.feature_names) == set(load_feature_space(DATA).names)


def test_matrix_a_full_rank(engine):
    fm = engine["matrix"]
    rep = fm.check_injectivity()
    assert rep["column_rank"] == 24          # §2.4: columns linearly independent
    assert rep["condition_number"] < 1e3     # healthy (A^T A)^{-1} regime
    # near-duplicate rows exist in the wild — the report surfaces a sample
    assert isinstance(rep["near_duplicate_rows"], list)


def test_evaporation_physics_real_pubchem(space):
    model, k, report = load_evaporation_physics(DATA, space.names)
    # chemically plausible enthalpies: E/R ≈ 5000-9000 K (~42-75 kJ/mol)
    for cls, er in report["class_E_over_R"].items():
        assert 4000 < er < 12000, f"{cls}: E/R={er} outside plausible range"
    assert report["n_molecules_used"] >= 10
    c25 = model(25.0)
    assert np.allclose(c25, 1.0, atol=0.02)  # reference point
    assert np.all(model(40.0) > 1.0)         # heat intensifies evaporation
    assert np.all(model(5.0) < 1.0)          # cold suppresses it
    assert np.all(k > 0)


def test_trauma_mask_seed_maps_onto_accords(space):
    mask, unmapped = load_trauma_mask(DATA, space.names)
    v = mask.as_vector()
    assert v.size == len(space.names)
    assert np.all((v >= 0) & (v <= 1))       # 0.0 = absolute removal is sanctioned (§8.3)
    # strongest suppression wins per alias target: soap(0.0) < chlorine(0.1)
    # -> fresh; antiseptic(0.5) < metallic(0.7) -> synthetic
    assert v[space.names.index("fresh")] == 0.0
    assert v[space.names.index("synthetic")] == 0.5
    assert isinstance(unmapped, list) and unmapped == []


def test_weather_real_tehran():
    w = load_weather(DATA)
    assert w["city"] == "Tehran"
    assert -10 < w["t_env_c"] < 50
    assert w["min_t_env_c"] <= w["t_env_c"] <= w["max_t_env_c"]
    assert w["n_hours"] >= 300


def test_allergens_eu_list():
    allergens = load_allergens(DATA)
    assert len(allergens) == 25
    assert any("limonene" in a.lower() for a in allergens)


def test_bio_references():
    bio = load_bio_references(DATA)
    assert "skin_ph" in bio
    assert 4.0 < bio["skin_ph"]["mean"] < 6.0   # Lambers 2006: 4.93 ± 0.45


def test_crossmodal_seeds(space):
    M, unmapped = load_crossmodal_seeds(DATA, space.names)
    assert M.shape == (len(space.names), 2)
    # direction priors whose row_feature is not an accord are reported as
    # unmapped and contribute zeros — never NaN
    assert not np.isnan(M).any()
    assert isinstance(unmapped, list)


def test_build_real_engine_end_to_end(engine):
    chain = engine["chain"]
    assert chain.A.shape[1] == 24
    assert chain.temperature_mode == "perceived"
    # end-to-end ranking on real data with the real Tehran temperature
    need = np.zeros(24)
    for f, v in [("woody", 0.9), ("vanillic", 0.8), ("citrus", 0.4)]:
        need[chain.feature_names.index(f)] = v
    res = chain.run(need, T_env=engine["weather"]["t_env_c"], B_type=1.0)
    scores = [r["score"] for r in res.ranking]
    assert scores == sorted(scores, reverse=True)
    assert res.ranking[0]["score"] > 0
    assert res.custom_formulation.shape == (24,)


def test_real_engine_ranking_is_physically_sensible(engine):
    # two exact properties of the physics:
    # (1) a single-column need has a temperature-invariant argmax on the RAW
    #     scaled matrix (monotone column scaling never reorders one column);
    # (2) through the full chain (rank-k reconstruction DOES mix columns, so
    #     near-ties may reorder legitimately), scores still scale with heat.
    chain = engine["chain"]
    need = np.zeros(24)
    j = chain.feature_names.index("woody")
    need[j] = 1.0
    hot = chain.run(need, T_env=45.0, B_type=1.0)
    cold = chain.run(need, T_env=5.0, B_type=1.0)
    assert hot.S.max() > cold.S.max()                                # physics scales it
    # (1) raw-column invariance
    A_hot = chain._temperature_matrix(45.0)
    A_cold = chain._temperature_matrix(5.0)
    assert int(np.argmax(A_hot[:, j])) == int(np.argmax(A_cold[:, j]))
    # sanity: both rankings valid
    assert len(hot.ranking) > 0 and len(cold.ranking) > 0


def test_accord_note_class_mapping_covers_all_features(space):
    unmapped = [f for f in space.names if f not in ACCORD_NOTE_CLASS]
    assert unmapped == []  # every real accord classified top/heart/base


def test_full_catalog_spectral_health(engine):
    eng = SpectralEngine(engine["matrix"].data)
    var = eng.variance_explained()
    assert var[0] > 0.08            # a dominant first eigen-perfume exists
    assert float(var.sum()) == pytest.approx(1.0)
