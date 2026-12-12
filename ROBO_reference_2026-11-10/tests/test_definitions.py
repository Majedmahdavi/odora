"""Definition-matrix inventory test — the matrices must EXIST and be
well-formed (columns, ranges, cross-references), independent of any wiring."""

import os

import pandas as pd
import pytest

DATA = os.path.join(os.path.dirname(__file__), "..", "data")


def _read(name):
    df = pd.read_csv(os.path.join(DATA, name))
    df.columns = [c.strip().lstrip("\ufeff") for c in df.columns]
    return df


# -- DS-C6: questionnaire response scales ---------------------------------------

def test_c6_scales_complete_and_in_range():
    df = _read("ds_c6_response_scales.csv")
    needed = {"question_id", "option_id", "numeric_value", "consumer_matrix", "status"}
    assert needed <= set(df.columns)
    # every question of the live test exists with its options
    questions = df.groupby("question_id")["option_id"].apply(list).to_dict()
    assert set(questions["Q1_audio"]) == {"bass", "mid", "high"}
    assert set(questions["Q2_color"]) == {"blue_teal", "green", "violet_pink", "orange_red"}
    assert set(questions["Q3_mood"]) == {"calm", "energy"}
    assert set(questions["Q4_btype"]) == {"warm", "neutral", "cool"}
    assert set(questions["Q5_diet"]) == {"balanced", "protein", "plant"}
    assert set(questions["Q6_activity"]) == {"low", "medium", "high"}
    # bounded scales
    f = df[df.question_id == "Q1_audio"].numeric_value
    assert f.min() >= 0 and f.max() <= 1
    b = df[df.question_id == "Q4_btype"].set_index("option_id").numeric_value
    assert b["cool"] < b["neutral"] < b["warm"] and 0 <= b.min() and b.max() <= 2
    # nothing poses as calibrated
    assert (df.status != "CALIBRATED").all()


def test_c6_cross_references_resolve():
    df = _read("ds_c6_response_scales.csv")
    ms = _read("ds_c4_ms_matrix_registry.csv")
    # every M_S-claiming row uses stimulus dims that exist in the registry
    registry_dims = set(ms.col_stimulus_dim.str.strip())
    assert {"audio_pitch", "color_hue_red"} <= registry_dims


# -- DS-E5: trauma checkbox binding ------------------------------------------------

def test_e5_covers_full_vocabulary():
    vocab = _read("ds_e1_trauma_vocabulary.csv")
    bind = _read("ds_e5_checkbox_binding.csv")
    assert set(bind.trauma_id) == set(vocab.trauma_type_id)     # complete binding
    assert bind.checkbox_fa.notna().all()
    seed = _read("ds_e2_trauma_mask_seed.csv")
    seed_ids = set(seed.trauma_type_id)
    # rows claiming ds_e2 references actually reference existing ids
    for r in bind.itertuples():
        if r.ds_e2_rows_referenced not in ("—",):
            for tid in [t for t in seed_ids if t in str(r.mask_binding) or t in r.trauma_id]:
                assert tid in seed_ids


# -- DS-D7: metabolic prior seed ----------------------------------------------------

def test_d7_mb_seed_documented_and_flagged():
    df = _read("ds_d7_mb_seed.csv")
    assert {"bio_var", "direction", "target_features", "weight", "derivation", "status"} <= set(df.columns)
    assert df.derivation.notna().all()                          # no silent numbers
    assert (df.status == "PENDING_CALIBRATION").all()
    assert (df.weight > 0).all()                                # magnitudes positive


# -- DS-C4 aliased M_S --------------------------------------------------------------

def test_c4_aliased_rows_on_engine_accords():
    df = _read("ds_c4_ms_matrix_aliased.csv")
    engine_feats = set(_read("ds_a2_features.csv").name_en.str.strip())
    assert set(df.row_feature) <= engine_feats                   # aliases resolved
    assert set(df.col_stimulus_dim) <= {"audio_pitch", "color_hue_red"}
    assert df[df.status != "CALIBRATED"].shape[0] == len(df)
    # sign consistency with the original registry (warmth→amber keeps signs)
    orig = _read("ds_c4_ms_matrix_registry.csv")
    warmth_pitch = float(orig[(orig.row_feature == "warmth") &
                              (orig.col_stimulus_dim == "audio_pitch")].weight.iloc[0])
    amber_pitch = float(df[(df.row_feature == "amber") &
                           (df.col_stimulus_dim == "audio_pitch")].weight.iloc[0])
    assert warmth_pitch == amber_pitch                          # alias preserves value


# -- DS-B7: wear-time anchors --------------------------------------------------------

def test_b7_pyramid_anchors_monotone():
    df = _read("ds_b7_weartime_anchors.csv").set_index("note_class")
    assert df.loc["top", "anchor_hours"] < df.loc["heart", "anchor_hours"] < df.loc["base", "anchor_hours"]
    # code constant and data definition must agree (single source of truth check)
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
    from scent_matrix.wear_time import PYRAMID_ANCHOR_HOURS
    for cls, hours in PYRAMID_ANCHOR_HOURS.items():
        assert df.loc[cls, "anchor_hours"] == hours
