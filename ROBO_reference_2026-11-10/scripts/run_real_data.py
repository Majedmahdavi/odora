"""End-to-end demo of the Scent-Matrix engine on the REAL datasets.

Builds the full operator chain from E:\\ROBO\\data (39,987 real perfumes,
24 accord features, PubChem-calibrated evaporation physics, Tehran weather
context, trauma-mask seed), then recommends for a sample user need vector
with per-feature explanations.
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np

from scent_matrix.data_io import build_real_engine
from scent_matrix.interpret import explain_ranking


def main() -> None:
    data_dir = str(Path(__file__).resolve().parents[1] / "data")
    t0 = time.time()
    eng = build_real_engine(data_dir)
    chain, fm = eng["chain"], eng["matrix"]
    print(f"engine built from real data in {time.time() - t0:.1f}s")
    print(f"catalog: {fm.data.shape[0]} perfumes x {fm.data.shape[1]} features (Parfumo via TidyTuesday)")

    rep = fm.check_injectivity()
    print(f"§2.4 injectivity: rank {rep['column_rank']}/{fm.m_features}, "
          f"cond {rep['condition_number']:.1f}, duplicate-pair sample: {len(rep['near_duplicate_rows'])}")

    pr = eng["physics_report"]
    print(f"temperature physics (Clausius-Clapeyron from PubChem, {pr['n_molecules_used']} molecules): "
          f"E/R = " + ", ".join(f"{cls}={er:.0f}" for cls, er in pr["class_E_over_R"].items()))
    if pr["classes_without_data_fallback_heart"]:
        print(f"  note: classes without BP+VP data fell back to 'heart': {pr['classes_without_data_fallback_heart']}")

    w = eng["weather"]
    print(f"context: {w['city']} {w['timestamp']} — {w['t_env_c']} C (range {w['min_t_env_c']:.1f}..{w['max_t_env_c']:.1f} C, {w['n_hours']} h)")
    print(f"trauma-mask seed applied; unmapped seed features reported: {eng['unmapped_trauma_features']}")
    print(f"allergen vocabulary (EU Annex III): {len(eng['allergens'])} substances")

    # sample user need: woody-vanillic orientation with fresh-citrus lift
    need = np.zeros(len(chain.feature_names))
    for f, v in [("woody", 0.9), ("vanillic", 0.8), ("musky", 0.7), ("citrus", 0.4), ("fresh", 0.3)]:
        need[chain.feature_names.index(f)] = v

    t0 = time.time()
    res = chain.run(need, T_env=w["t_env_c"], B_type=1.0)
    print(f"\npipeline run (perceived mode, Tehran today) over {fm.data.shape[0]} perfumes: {time.time() - t0:.2f}s")
    print("top 5 recommendations:")
    for r in res.ranking[:5]:
        print(f"  #{r['rank']} {r['perfume'][:56]:<56} score={r['score']:.3f}  cos={r['cosine_to_need']:.3f}")

    print("\ntop-3 explanations (§12.5):")
    A_final = res.step_trace["step7_A_filtered"]
    u_eff = res.step_trace["step5_u_adjusted"]
    for item in explain_ranking(A_final, u_eff, perfume_names=fm.perfume_names,
                                feature_names=chain.feature_names, top_perfumes=3):
        parts = ", ".join(f"{p['feature']}={p['contribution']:+.3f}" for p in item["explanation"]["parts"])
        print(f"  {item['perfume'][:44]:<44} {parts}")

    # custom formulation vector (mode B output)
    print("\ncustom-formulation spec (mode B, adjusted need):")
    top_feats = np.argsort(-res.custom_formulation)[:6]
    print("  " + ", ".join(f"{chain.feature_names[j]}={res.custom_formulation[j]:.3f}" for j in top_feats))


if __name__ == "__main__":
    main()
