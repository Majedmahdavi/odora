"""End-to-end demo of the Scent-Matrix operator chain (§14).

Runs the full 13-step pipeline on a small synthetic catalog with the
doc's reference worked example (§7.3), the hospital-trauma mask (§8.4),
and prints the ranking with per-feature explanations (§12.5).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np

from scent_matrix.context import PhysicalOperator, PsychologicalMask
from scent_matrix.coupling import CouplingMap, FTotal, PhysicalBlock, PsychologicalBlock
from scent_matrix.interpret import explain_ranking
from scent_matrix.pipeline import OperatorChain
from scent_matrix.robustness import Normalizer
from scent_matrix.temperature import ExponentialEvaporation, worked_example


def main() -> None:
    print("=== §7.3 reference worked example ===")
    ex = worked_example()
    print(f"25C: S = {ex['S_normal'].round(3)}  -> winner B")
    print(f" 5C: S = {ex['S_cold'].round(3)}  -> winner B (A collapses)")
    print(f"coupling example: [40,37] --alpha=0.5--> {CouplingMap.reference_example()['y_phys']}")

    print("\n=== full 13-step operator chain ===")
    rng = np.random.default_rng(2026)
    n, m = 20, 6
    A = rng.random((n, m))
    names = ["sillage", "longevity", "spice", "sweet", "powder", "soapy"]
    perfumes = [f"perfume_{i + 1}" for i in range(n)]

    chain = OperatorChain(
        A=A,
        feature_names=names,
        perfume_names=perfumes,
        F_total=FTotal(
            b_phys=PhysicalBlock(alpha=0.5, beta=0.2),
            b_psych=PsychologicalBlock(diag=[1.0, 0.9, 0.8, 0.7, 0.6, 1.0]),
        ),
        phys=PhysicalOperator(k=np.array([0.01, -0.03, 0.0, 0.002, -0.002, 0.0])),
        mask=PsychologicalMask.from_trauma_profile(names, suppress={"soapy": 0.0}),
        need_normalizer=Normalizer(np.zeros(m), np.ones(m)),
        context_normalizer=Normalizer(np.zeros(8), np.ones(8)),
        evaporation=ExponentialEvaporation(
            anchors_T=[25.0, 40.0],
            anchors_c=np.stack([np.ones(m), np.array([1.4, 0.6, 1.0, 1.1, 0.9, 1.0])]),
        ),
    )

    u_raw = np.array([0.5, 0.9, 0.2, 0.3, 0.4, 0.0])       # medium sillage, high longevity
    ctx = np.concatenate([[0.9, 0.6], [0.1, 0.0, 0.0, 0.0, 0.0, 0.9]])  # trauma: soap
    res = chain.run(u_raw, T_env=32.0, B_type=1.2, raw_context=ctx)

    print("steps executed:", ", ".join(res.step_trace.keys()))
    print(f"\nranking (top 5) at T=32C, warm-type body, soap trauma:")
    for r in res.ranking[:5]:
        print(f"  #{r['rank']:>2} {r['perfume']:<12} score={r['score']:.3f}  cos={r['cosine_to_need']:.3f}")
    na = res.nearest_achievable
    print(f"nearest achievable ({na['space']} space): {na['perfume']} (d={na['distance']:.3f})")

    print("\ntop-3 explanations (§12.5 interpretability):")
    A_final = res.step_trace["step7_A_filtered"]
    u_eff = res.step_trace["step5_u_adjusted"]
    for item in explain_ranking(A_final, u_eff, perfume_names=perfumes, feature_names=names, top_perfumes=3):
        parts = ", ".join(
            f"{p['feature']}={p['contribution']:+.3f}" for p in item["explanation"]["parts"]
        )
        print(f"  {item['perfume']}: {parts}")

    if res.warnings:
        print("\nwarnings:", *res.warnings, sep="\n  - ")


if __name__ == "__main__":
    main()
