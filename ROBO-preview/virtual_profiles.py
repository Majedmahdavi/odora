"""Translate anonymous example preferences into research-only perceptual targets."""

import json
from pathlib import Path

import numpy as np

from profile_preview import DATA, ProfilePreview
from scent_matrix.olfaction import ACCORDS, fit_perceptual_basis_from_pyrfume
from scent_matrix.perceptual_basis import VirtualCatalog


def main():
    basis, fit = fit_perceptual_basis_from_pyrfume(str(DATA / "external/pyrfume"))
    model = ProfilePreview()
    order = [model.features.index(name) for name in ACCORDS]
    chain = model.engine["chain"]
    catalog = VirtualCatalog(basis, catalog_A=chain.A[:, order], catalog_names=chain.perfume_names)
    examples = {
        "warm_calm": ({"Q1_audio": "bass", "Q2_color": "orange_red", "Q3_mood": "calm"}, []),
        "bright_energetic": ({"Q1_audio": "high", "Q2_color": "blue_teal", "Q3_mood": "energy"}, []),
        "bright_energetic_avoids_soap": ({"Q1_audio": "high", "Q2_color": "blue_teal",
                                          "Q3_mood": "energy"}, ["soap_antiseptic"]),
    }
    records = {}
    for name, (answers, avoid) in examples.items():
        result, details = model.recommend(answers, avoid, temp_c=25, hours=0)
        need = result.step_trace["step1_2_u_normalized"][order]
        goal = need * [details["mask"].get(accord, 1) for accord in ACCORDS]
        # 40% is the reference demo's diversity cap on abstract group coordinates.
        caps = dict.fromkeys(range(len(fit["groups"])), .4)
        x, prediction = catalog.recommend_composition(goal, allergen_caps=caps)
        assert np.isclose(x.sum(), 1) and x.min() >= 0 and x.max() <= .400001
        records[name] = {
            "objective": float(goal @ prediction),
            "abstract_group_coordinates": {g: round(float(v), 5) for g, v in zip(fit["groups"], x) if v > 1e-5},
            "model_predicted_accords": dict(zip(ACCORDS, prediction.tolist())),
            "similar_perfumes": catalog.nearest_catalog_anchors(prediction, top=3),
        }
    report = {"interpretation": "Functional-group coordinates predicted by the 15-group Leffingwell baseline. "
              "The coordinates are a mathematical search result. Mixture perception and physical feasibility require experiments.",
              "results": records}
    path = Path(__file__).with_name("virtual-profiles.json")
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Computed {len(records)} targets from {fit['n_molecules']} molecules")


if __name__ == "__main__":
    main()
