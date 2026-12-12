"""Isolated ROBO profile integration using uncalibrated reference seeds."""

import csv
from dataclasses import replace
from pathlib import Path
from math import isfinite

import numpy as np

from scent_matrix.context import PsychologicalMask
from scent_matrix.data_io import TRAUMA_FEATURE_ALIASES, build_real_engine
from scent_matrix.profile import build_need_vector
from scent_matrix.wear_time import DurationAwareEvaporation


DATA = Path(__file__).resolve().parents[1] / "ROBO_reference_2026-11-10" / "data"


def read_rows(filename):
    with (DATA / filename).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


class ProfilePreview:
    def __init__(self, max_perfumes=None, catalog_scope="current"):
        self.engine = build_real_engine(str(DATA), max_perfumes, apply_trauma_seed=False)
        self.catalog_rows = None
        self.catalog_report = {"scope": "reference"}
        if catalog_scope == "current":
            from current_catalog import align
            self.catalog_rows, self.catalog_report = align(self.engine)
        elif catalog_scope != "reference":
            raise ValueError("Unknown catalog scope")
        self.features = self.engine["chain"].feature_names
        self.scales = {
            (row["question_id"], row["option_id"]): float(row["numeric_value"])
            for row in read_rows("ds_c6_response_scales.csv")
        }
        self.questions = {question for question, _ in self.scales}
        self.sensory = np.zeros((len(self.features), 2))
        dimensions = ["audio_pitch", "color_hue_red"]
        for row in read_rows("ds_c4_ms_matrix_aliased.csv"):
            self.sensory[self.features.index(row["row_feature"]),
                         dimensions.index(row["col_stimulus_dim"])] = float(row["weight"])
        self.lifestyle = {
            row["bio_var"]: (row["direction"], row["target_features"], float(row["weight"]))
            for row in read_rows("ds_d7_mb_seed.csv")
        }
        self.bindings = {row["trauma_id"] for row in read_rows("ds_e5_checkbox_binding.csv")}
        self.mask_rows = read_rows("ds_e2_trauma_mask_seed.csv")
        self.anchors = {row["note_class"]: float(row["anchor_hours"])
                        for row in read_rows("ds_b7_weartime_anchors.csv")}

    def recommend(self, answers, avoid=(), *, temp_c, hours=0):
        if not isfinite(temp_c) or temp_c <= -273.15 or not isfinite(hours) or hours < 0:
            raise ValueError("Expected finite Celsius temperature and nonnegative wear hours")
        if answers.keys() - self.questions:
            raise ValueError("Unknown profile question")
        try:
            values = {question: self.scales[question, option] for question, option in answers.items()}
            pitch = values["Q1_audio"]
            hue = values["Q2_color"]
        except KeyError as error:
            raise ValueError(f"Missing sensory answer or unknown option: {error}") from error

        prior = np.full(len(self.features), self.lifestyle["bio_default_floor"][2])
        diet = values.get("Q5_diet", 0)
        activity = values.get("Q6_activity", 0.5) - 0.5
        # Diet offsets use the C6 magnitude. Activity weights reach the seed's
        # full magnitude at either endpoint in the C6 scale.
        for offset, positive, negative in (
            (diet, "diet_protein_offset", "diet_plant_offset"),
            (activity / 0.3, "activity_high", "activity_low"),
        ):
            if offset:
                _, targets, weight = self.lifestyle[positive if offset > 0 else negative]
                for feature in targets.split(" (", 1)[0].split("/"):
                    prior[self.features.index(feature)] += weight * offset
        need = build_need_vector(self.features, self.sensory, pitch, hue,
                                 mood=answers.get("Q3_mood"), bio_defaults=prior)

        selected = set(avoid)
        if selected - self.bindings:
            raise ValueError("Unknown avoidance option")
        applied = set()
        weights = {}
        for row in self.mask_rows:
            selection, feature = row["trauma_type_id"], row["feature"]
            target = TRAUMA_FEATURE_ALIASES.get(feature, feature)
            if selection in selected and target in self.features:
                weights[target] = min(weights.get(target, 1.0), float(row["mask_weight"]))
                applied.add(selection)

        base = self.engine["chain"]
        # Keeping all accord dimensions prevents a refitted low-rank projection
        # from increasing a perfume's raw score when an accord is suppressed.
        chain = replace(base, rank_k=min(base.A.shape),
                        mask=PsychologicalMask.from_trauma_profile(self.features, weights),
                        evaporation=DurationAwareEvaporation(base.evaporation, self.features,
                                                             anchors=self.anchors, hours=hours))
        result = chain.run(need, T_env=temp_c, B_type=values.get("Q4_btype", 1.0),
                           with_projection=False)
        return result, {"mask": weights, "unsupportedAvoidances": sorted(selected - applied)}
