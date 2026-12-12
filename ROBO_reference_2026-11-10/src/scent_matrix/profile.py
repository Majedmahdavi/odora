"""The user-profile subsystem (plan doc 04, part implemented with real data).

What is REAL today (marked R) vs awaiting the human study (marked P):
- R  sensory embedding M_S: direction-prior seed from DS-C4 registry
- R  trauma mask: DS-E2 seed values (the lesson examples, survey-calibration
     pending)
- R  biological reference defaults: DS-D3 literature values (skin pH)
- R  context temperature: live weather (Open-Meteo) or DS-G1 sample
- R  concept->accord shift: the doc §12.4 qualitative mapping table
- P  calibrated M_S magnitudes, trauma weights per user, w1/w2/w3 blend —
     every PENDING item keeps an explicit placeholder and provenance here.

Flow (4-stage user journey, part-2 §3 — taste is never asked directly):
  answers -> (f, c) sensory + lifestyle + trauma/mood
          -> X_user = [sensory | bio | psych]
          -> need vector u = M_S(f,c) + concept-shift + bio-default  (R parts)
          -> engine.run at live temperature with the trauma mask applied
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .context import ContextVector
from .psychometrics import QUALITATIVE_MAPPING
from .scoring import cosine_similarity

__all__ = ["UserProfile", "build_need_vector", "apply_reliability_gates"]

#: registry feature -> accord aliases for M_S rows whose row_feature is not an
#: accord name (documented heuristic, same spirit as TRAUMA_FEATURE_ALIASES)
SENSORY_FEATURE_ALIASES = {"warmth": "amber", "cool": "fresh"}

MOOD_CONCEPTS = ("calm", "energy")  # the two §12.4 concepts the questionnaire asks


def build_need_vector(feature_names: list[str], M_S: np.ndarray,
                      frequency: float, color_hue: float,
                      mood: str | None = None,
                      mood_weight: float = 0.5,
                      bio_defaults: np.ndarray | None = None,
                      bio_weight: float = 0.3) -> np.ndarray:
    """u = M_S [f, c]^T + mood-concept shift + bio prior, clipped to [0,1].

    M_S magnitudes are direction priors (sign-only, DS-C4 PENDING_CALIBRATION),
    so the embedding term is normalized to a bounded contribution."""
    u = np.asarray(M_S @ np.array([frequency, color_hue], dtype=float), dtype=float)
    scale = np.abs(u).max()
    if scale > 0:
        u = u / scale                      # sign-prior -> bounded direction
    if mood is not None:
        if mood not in MOOD_CONCEPTS:
            raise ValueError(f"mood must be one of {MOOD_CONCEPTS}")
        row = QUALITATIVE_MAPPING[mood]     # {spicy, sweet, powdery} per §12.4
        for feat, val in row.items():
            if feat in feature_names:
                u[feature_names.index(feat)] += mood_weight * val
    if bio_defaults is not None:
        u = u + bio_weight * np.asarray(bio_defaults, dtype=float)
    return np.clip(u, 0.0, 1.0)


def apply_reliability_gates(ratings: np.ndarray, alpha_min: float = 0.70,
                            icc_min: float = 0.70, test_retest: np.ndarray | None = None) -> dict:
    """Instrument gates from the study protocol (plan §2): Cronbach alpha per
    modality block and test-retest ICC — computed, judged, reported."""
    from .psychometrics import cronbach_alpha, test_retest_icc

    out = {"alpha": cronbach_alpha(ratings), "alpha_gate": None}
    out["alpha_gate"] = out["alpha"] is not None and out["alpha"] >= alpha_min
    if test_retest is not None:
        out["icc"] = test_retest_icc(ratings, test_retest)
        out["icc_gate"] = out["icc"] is not None and out["icc"] >= icc_min
    return out


@dataclass
class UserProfile:
    """One user's answers and everything derived from them."""

    # stage-1 psychophysics (indirect — never "which perfume do you like")
    frequency: float            # matched audio pitch, normalized [0,1]
    color_hue: float            # matched hue position, normalized [0,1]
    mood: str | None = None     # semantic-differential concept: calm | energy
    # stage-2 lifestyle (metabolic prior — magnitudes PENDING the study)
    diet: str = "balanced"      # balanced | protein-heavy | plant-heavy
    activity: float = 0.5       # weekly activity level [0,1]
    # stage-3 context & psychology
    body_type: float = 1.0      # B in [0,2], self-reported warm/cool type
    traumas: list[str] = field(default_factory=list)   # DS-E1 vocabulary ids
    city: str = "Tehran"

    def to_context(self, T_env: float) -> ContextVector:
        return ContextVector.normalized(T_env=T_env, B_type=self.body_type,
                                        Psi_trauma=np.zeros(1))

    def need_vector(self, feature_names: list[str], M_S: np.ndarray,
                    bio_defaults: np.ndarray | None = None) -> np.ndarray:
        return build_need_vector(feature_names, M_S, self.frequency,
                                 self.color_hue, mood=self.mood,
                                 bio_defaults=bio_defaults)

    def similarity_to(self, need: np.ndarray, perfume_row: np.ndarray) -> float:
        return cosine_similarity(need, perfume_row)
