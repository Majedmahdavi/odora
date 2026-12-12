"""Part 2 §3 — the user journey: psychophysics test -> lifestyle profiling ->
matrix mapping -> output (recommendation list / custom formulation).

No stage ever asks the user for perfume taste directly.
"""

import numpy as np
import pytest

from scent_matrix.context import PhysicalOperator, PsychologicalMask
from scent_matrix.coupling import FTotal, PhysicalBlock, PsychologicalBlock
from scent_matrix.cross_modal import SensoryEmbedding, MetabolicEmbedding
from scent_matrix.integration import feature_concatenation
from scent_matrix.pipeline import OperatorChain
from scent_matrix.robustness import Normalizer
from scent_matrix.temperature import ExponentialEvaporation


@pytest.fixture
def journey():
    rng = np.random.default_rng(99)
    n, m = 15, 6
    A = rng.random((n, m))
    names = ["sillage", "longevity", "spice", "sweet", "powder", "soapy"]
    return {
        "A": A,
        "names": names,
        "perfumes": [f"perfume_{i + 1}" for i in range(n)],
        "M_S": SensoryEmbedding(rng.random((m, 2)) * 0.4),      # N x 2 (§5.3)
        "M_B": MetabolicEmbedding(rng.random((m, 3)) * 0.3),    # lifestyle -> features (§5.4)
    }


def build_chain(journey):
    F = FTotal(
        b_phys=PhysicalBlock(alpha=0.5, beta=0.2),
        b_psych=PsychologicalBlock(diag=[1.0, 0.9, 0.8, 0.7, 0.6, 1.0]),
    )
    phys = PhysicalOperator(k=np.array([0.01, -0.03, 0.0, 0.002, -0.002, 0.0]))
    mask = PsychologicalMask.from_trauma_profile(
        journey["names"], suppress={"soapy": 0.0}   # hospital-trauma example
    )
    need_norm = Normalizer(np.zeros(6), np.ones(6))
    ctx_norm = Normalizer(np.zeros(8), np.ones(8))
    evap = ExponentialEvaporation(
        anchors_T=[25.0, 40.0],
        anchors_c=np.stack([np.ones(6), np.array([1.4, 0.6, 1.0, 1.1, 0.9, 1.0])]),
    )
    return OperatorChain(
        A=journey["A"], feature_names=journey["names"], perfume_names=journey["perfumes"],
        F_total=F, phys=phys, mask=mask, need_normalizer=need_norm,
        context_normalizer=ctx_norm, evaporation=evap,
    )


def test_stage1_psychophysics_embeds_sensory(journey):
    # stage 1: visual/auditory choices -> v_sensory = M_S [f, c]^T
    v = journey["M_S"](f=0.7, c=0.3)
    assert v.shape == (journey["A"].shape[1],)
    assert np.all(v >= 0)


def test_stage2_lifestyle_embeds_bio(journey):
    # stage 2: diet / activity / climate -> v_metabolic = M_B bio
    v = journey["M_B"]([0.4, 0.8, 0.2])
    assert v.shape == (journey["A"].shape[1],)


def test_stage3_matrix_mapping_and_output(journey):
    # stage 3+4: augmented vector -> F_total preprocessing -> S = A(F_total x)
    # -> ranked list (mode A) and custom formulation vector (mode B).
    v_sens = journey["M_S"](0.7, 0.3)
    v_bio = journey["M_B"]([0.4, 0.8, 0.2])
    psych = np.array([0.2, 0.1, 0.0, 0.0, 0.0, 0.9])  # trauma: soapy aversion
    u_raw = np.clip(v_sens + v_bio + psych * 0.5, 0, 1)          # feature-space need (6)
    x_ctx = np.concatenate([[0.8, 0.6], psych])              # context: phys|psych (8 = F_total dim)

    chain = build_chain(journey)
    res = chain.run(u_raw, T_env=30.0, B_type=1.1, raw_context=x_ctx)

    assert len(res.ranking) == journey["A"].shape[0]
    scores = [r["score"] for r in res.ranking]
    assert scores == sorted(scores, reverse=True)          # mode A: ranked list
    assert res.custom_formulation.shape == (journey["A"].shape[1],)  # mode B spec


def test_hospital_trauma_shapes_the_recommendation(journey):
    # the soap-masked pipeline must rank heavily-soapy perfumes lower than
    # the same pipeline without the mask
    chain = build_chain(journey)
    u = np.full(6, 0.4)
    masked = chain.run(u, T_env=25.0, B_type=1.0).S

    chain.mask = PsychologicalMask(np.ones(6))
    unmasked = chain.run(u, T_env=25.0, B_type=1.0).S

    soapy = journey["A"][:, 5]
    high_soapy = soapy > np.median(soapy)
    assert np.mean(masked[high_soapy] - unmasked[high_soapy]) < np.mean(
        masked[~high_soapy] - unmasked[~high_soapy]
    )
