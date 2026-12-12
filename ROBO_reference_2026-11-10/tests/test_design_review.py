"""Architecture revision 2026-11-09 — the four review decisions, tested.

Sources: docs/01_ARCHITECTURE.md appendix ب-۱..ب-۴ (findings RY-5, RY-3,
RY-17/ML-3, ML-4), each verified against the derivation analyses.
"""

import warnings

import numpy as np
import pytest

from scent_matrix.context import PhysicalOperator, PsychologicalMask, synthesis_equation
from scent_matrix.conditional import (
    ConditionalTraumaTable,
    choose_conditional_model,
    MIN_LEVELS_TO_DISTINGUISH,
)
from scent_matrix.temperature import (
    ExponentialEvaporation,
    second_difference,
    arrhenius_second_difference,
    select_temperature_model,
)
from scent_matrix.chembio import (
    identifiability_requirements,
    is_M_identified,
    single_state_ambiguity_dimension,
)
from scent_matrix.coupling import FTotal, PhysicalBlock, PsychologicalBlock
from scent_matrix.pipeline import OperatorChain
from scent_matrix.robustness import Normalizer


# -- ب-۱: one temperature path, never both -----------------------------------

def test_double_application_cancellation_is_real():
    # the refuted design: same c on both sides cancels the operator exactly
    A = np.array([[0.9, 0.3], [0.4, 0.8]])
    c, u = np.array([0.4, 1.2]), np.array([0.5, 0.9])
    assert np.allclose((A * c[None, :]) @ (u / c), A @ u)


def test_synthesis_equation_modes_and_forbidden_both():
    A = np.array([[0.9, 0.3], [0.4, 0.8]])
    u = np.array([0.5, 0.9])
    phys = PhysicalOperator(k=np.array([0.02, -0.03]))
    mask = np.ones(2)
    S_base = synthesis_equation(A, mask, u, T=25.0, B=1.0, phys=phys, mode="compensated")
    assert np.allclose(S_base, [0.72, 0.92])  # neutral reference: §7.3 numbers
    S_perceived = synthesis_equation(A, mask, u, T=40.0, B=1.0, phys=phys, mode="perceived")
    S_compensated = synthesis_equation(A, mask, u, T=40.0, B=1.0, phys=phys, mode="compensated")
    assert not np.allclose(S_perceived, S_compensated)  # genuinely different re-weightings
    with pytest.raises(ValueError, match="RY-5"):
        synthesis_equation(A, mask, u, T=40.0, B=1.0, phys=phys, mode="both")


def test_pipeline_temperature_mode_perceived_default():
    rng = np.random.default_rng(11)
    A = rng.random((8, 5))
    chain = OperatorChain(
        A=A, feature_names=[f"f{j}" for j in range(5)],
        perfume_names=[f"p{i}" for i in range(8)],
        F_total=FTotal(PhysicalBlock(0.5, 0.2), PsychologicalBlock(diag=np.ones(5))),
        phys=PhysicalOperator(k=np.array([0.01, -0.02, 0.0, 0.005, -0.004])),
        mask=PsychologicalMask(np.ones(5)),
        need_normalizer=Normalizer(np.zeros(5), np.ones(5)),
        context_normalizer=Normalizer(np.zeros(7), np.ones(7)),
        evaporation=ExponentialEvaporation(
            anchors_T=[25.0, 40.0],
            anchors_c=np.stack([np.ones(5), np.array([1.4, 0.6, 1.0, 1.1, 0.9])]),
        ),
    )
    res = chain.run(np.full(5, 0.5), T_env=40.0, B_type=1.0)
    # perceived mode: catalog scaled, need untouched
    assert res.step_trace["temperature_mode"] == "perceived"
    assert not np.allclose(res.step_trace["step6_AT"], A)          # catalog scaled
    assert np.allclose(res.step_trace["step5_u_adjusted"], 0.5)    # need untouched
    # compensated mode: need adjusted, catalog raw
    chain.temperature_mode = "compensated"
    res2 = chain.run(np.full(5, 0.5), T_env=40.0, B_type=1.0)
    assert np.allclose(res2.step_trace["step6_AT"], A)             # catalog raw
    assert not np.allclose(res2.step_trace["step5_u_adjusted"], 0.5)
    # forbidden mode rejected
    chain.temperature_mode = "both"
    with pytest.raises(ValueError, match="RY-5"):
        chain.run(np.full(5, 0.5), T_env=40.0, B_type=1.0)


def test_monotonicity_reversal_warned():
    phys = PhysicalOperator(k=np.array([0.02, -0.02]), synergy=2.0)
    assert phys.check_monotonicity(B=1.2)           # 1 + 2*0.2 = 1.4 > 0
    assert not phys.check_monotonicity(B=0.4)       # 1 + 2*(-0.6) = -0.2 < 0
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        phys.scaling(T=40.0, B=0.4)
        assert any("monotonicity" in str(x.message).lower() for x in w)


# -- ب-۲: conditional trauma model selection ----------------------------------

def test_kronecker_iff_rank_one():
    c, psi = np.array([1.0, 0.5, 0.2]), np.array([0.3, 1.0])
    D_kron = np.outer(c, psi)                      # rank 1 by construction
    t_kron = ConditionalTraumaTable(D_kron)
    assert t_kron.is_kronecker() and t_kron.rank == 1
    factors = t_kron.kronecker_factors()
    assert np.allclose(np.outer(*factors), D_kron, atol=1e-8)
    rng = np.random.default_rng(5)
    D_gen = rng.random((3, 2))                     # generic: rank 2
    assert not ConditionalTraumaTable(D_gen).is_kronecker()


def test_interaction_double_difference_test():
    D = np.array([[0.5, 0.2], [0.5, 0.2], [0.5, 0.2]])   # additive α_i + β_a, no interaction
    t = ConditionalTraumaTable(D)
    assert not t.has_interaction()
    D_int = np.array([[0.5, 0.2], [0.4, 0.9], [0.1, 0.3]])  # genuine interaction
    assert ConditionalTraumaTable(D_int).has_interaction()
    # interaction dimension cost = (m−1)(q−1)
    assert ConditionalTraumaTable(D_int).interaction_dimension() == 2


def test_gating_characterization_and_minimum_levels():
    g = np.array([0.0, 0.5, 1.0])
    d1, d2 = np.array([0.6, 0.8, 0.9]), np.array([0.1, 0.0, 0.3])
    D_gate = np.outer(np.ones(3), d1) + np.outer(g, d2)   # gating by construction
    t = ConditionalTraumaTable(D_gate)
    assert t.is_gating(gate_vector=g)
    assert t.rank == int(np.linalg.matrix_rank(np.column_stack([d1, d2])))
    # with m=2 levels the test is impossible — indistinguishable
    t2 = ConditionalTraumaTable(D_gate[:2])
    assert t2.is_gating(gate_vector=g[:2]) is None
    assert MIN_LEVELS_TO_DISTINGUISH == 3


def test_break_even_three_class_decision():
    m, q, L = 3, 4, 10.0
    # prevalence just above the rank-1 threshold, far below the full threshold
    out = choose_conditional_model(pi_static_only=0.7, pi_rank1=0.28, pi_full=0.02,
                                   m=m, q=q, misfit_cost=L)
    assert out["thresholds"]["kronecker_over_static"] == pytest.approx((m - 1) / L)
    assert out["thresholds"]["full_over_kronecker"] == pytest.approx((m - 1) * (q - 1) / L)
    assert out["decision"] == "kronecker"
    # tiny conditional prevalence -> static wins
    assert choose_conditional_model(0.98, 0.01, 0.01, m, q, L)["decision"] == "static"
    # heavy full-interaction prevalence -> full wins
    assert choose_conditional_model(0.1, 0.1, 0.8, m, q, L)["decision"] == "full"


# -- ب-۳: identifiability of M / calibration metric ----------------------------

def test_M_identifiability_rank_condition():
    p, k = 3, 2
    rng = np.random.default_rng(7)
    H_full = rng.random((p, p))            # p independent states -> identified
    H_rank2 = rng.random((p, 2)) @ rng.random((2, p))  # rank 2 < p -> not identified
    G = rng.random((k, 5))
    assert is_M_identified(H_full)
    assert not is_M_identified(H_rank2)
    assert not is_M_identified(H_full, G=np.vstack([G, G]))   # rank G < k rows
    req = identifiability_requirements(k=k, p=p)
    assert req["vector_min_observations"] == p
    assert req["scalar_min_observations"] == k * p


def test_single_state_never_identifies_M():
    # {M : M h0 = v} has dimension k(p−1) for h0 ≠ 0 (finding RY-17)
    k, p = 4, 3
    assert single_state_ambiguity_dimension(k, p) == k * (p - 1)
    rng = np.random.default_rng(9)
    h0, v = rng.random(p), rng.random(k)
    M1 = rng.random((k, p))
    M2 = M1 + np.outer(rng.standard_normal(k), rng.standard_normal(p) @ h0 / (np.linalg.norm(h0) ** 2) * h0)
    # both solve M h0 = v_family... construct family members of the solution set:
    N = rng.standard_normal((k, p))
    N = N - np.outer(N @ h0, h0) / (h0 @ h0)     # N h0 = 0
    assert np.allclose((M1 + N) @ h0, M1 @ h0, atol=1e-10)  # same data, different M


def test_cosine_identifies_only_slope_difference():
    # scale-invariance of cosine: shifting every k_j by the same delta rescales
    # all g_j equally -> identical cosine to the need, different raw scores.
    A = np.array([[0.9, 0.3], [0.4, 0.8]])
    u = np.array([0.5, 0.9])
    T, Tref = 40.0, 25.0
    k = np.array([0.02, -0.03])
    g = np.exp(k * (T - Tref))
    g_shift = np.exp((k + 0.05) * (T - Tref))     # k -> k + 0.05 uniformly
    from scent_matrix.scoring import cosine_similarity

    cos1 = [cosine_similarity(u, row) for row in A * g[None, :]]
    cos2 = [cosine_similarity(u, row) for row in A * g_shift[None, :]]
    assert np.allclose(cos1, cos2)                       # cosine blind to uniform shift
    assert not np.allclose(A * g[None, :] @ u, A * g_shift[None, :] @ u)  # raw score sees it


# -- ب-۴: the D2 temperature-model test ----------------------------------------

def test_second_difference_zero_within_a_branch():
    model = ExponentialEvaporation(anchors_T=[25.0, 60.0],
                                   anchors_c=np.stack([np.ones(2), np.array([1.5, 0.5])]))
    ell = [np.log(model(T)[0]) for T in (30.0, 35.0, 40.0)]   # all within one branch
    assert abs(second_difference(ell)) < 1e-9


def test_second_difference_nonzero_at_breakpoint():
    model = ExponentialEvaporation(anchors_T=[25.0, 45.0, 60.0],
                                   anchors_c=np.stack([np.ones(2), np.array([1.5, 0.5]), np.array([1.8, 0.6])]))
    ell = [np.log(model(T)[0]) for T in (40.0, 45.0, 50.0)]   # straddles T_ref=45
    d2 = second_difference(ell)
    assert d2 != 0.0                                          # k·c·h signature present


def test_arrhenius_second_difference_formula():
    T, h, E_over_R = 300.0, 5.0, 5000.0
    expected = -E_over_R * 2 * h * h / (T * (T * T - h * h))
    assert arrhenius_second_difference(T, h, E_over_R) == pytest.approx(expected)
    # and it is never zero
    assert abs(arrhenius_second_difference(T, h, E_over_R)) > 0


def test_select_model_classifies_three_regimes():
    # log-linear data -> log-linear verdict
    T = np.array([30.0, 35.0, 40.0])
    ell_loglin = np.log(np.exp(0.02 * (T - 25.0)))
    out1 = select_temperature_model(T, ell_loglin)
    assert out1["verdict"] == "log-linear" and abs(out1["D2"]) < 1e-9
    # arrhenius data -> arrhenius verdict with recovered E/R
    E_over_R = 6000.0
    ell_arr = -E_over_R / T
    out2 = select_temperature_model(T, ell_arr)
    assert out2["verdict"] == "arrhenius"
    assert out2["E_over_R_fit"] == pytest.approx(E_over_R, rel=1e-6)
    # step change: one discontinuous jump
    ell_step = np.array([0.0, 0.0, 1.5])
    out3 = select_temperature_model(T, ell_step)
    assert out3["verdict"] == "step-change"


def test_select_model_requires_equally_spaced_temps():
    with pytest.raises(ValueError):
        select_temperature_model([30.0, 36.0, 40.0], np.zeros(3))


def test_monotonicity_warning_silent_on_cold_branch():
    # the synergy factor only engages above T_ref — a reversed factor is
    # harmless in the cold regime, so no warning should fire there
    phys = PhysicalOperator(k=np.array([0.02]), synergy=2.0)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        phys.scaling(T=10.0, B=0.4)   # cold: B never engages
        assert not any("monotonicity" in str(x.message).lower() for x in w)
        phys.scaling(T=40.0, B=0.4)   # hot: warning must fire
        assert any("monotonicity" in str(x.message).lower() for x in w)
