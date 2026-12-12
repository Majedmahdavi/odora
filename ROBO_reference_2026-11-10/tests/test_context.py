"""§8 — context vector, W_phys, M_Psi, synthesis equation, P_Psi, Kronecker."""

import numpy as np
import pytest

from scent_matrix.context import (
    ContextVector,
    PhysicalOperator,
    PsychologicalMask,
    NullSpaceProjector,
    synthesis_equation,
    conditional_mask_kronecker,
)


def test_context_vector_concatenation():
    # §8.1: C = [T_env, B_type, Psi_trauma]^T — heterogeneous components
    cv = ContextVector(T_env=40.0, B_type=1.2, Psi_trauma=[0.0, 0.3])
    v = cv.as_vector()
    assert v.tolist() == [40.0, 1.2, 0.0, 0.3]


def test_context_normalization():
    cv = ContextVector.normalized(37.0, 1.0, [0.2])
    assert np.all(cv.as_vector() >= 0) and np.all(cv.as_vector() <= 1)


def test_wphys_diagonal_and_synergy():
    # §8.2: diagonal operator; nonlinear T x B synergy (product, not sum)
    phys = PhysicalOperator(k=np.array([0.02, -0.03]), synergy=0.5)
    # neutral body type: pure temperature effect
    assert phys.effective_temperature(30.0, 1.0) == pytest.approx(30.0)
    # warm body in hot env: effective temp above ambient (synergy)
    T_eff = phys.effective_temperature(35.0, 1.5)
    assert T_eff > 35.0
    # cold env: no heat synergy amplification (hinge at T_ref)
    assert phys.effective_temperature(10.0, 1.5) == pytest.approx(10.0)
    M = phys.matrix(35.0, 1.5)
    assert M.shape == (2, 2)
    assert np.allclose(M, np.diag(phys.scaling(35.0, 1.5)))


def test_adjusted_need_hot_environment_raises_longevity_search():
    # §8.4 step 2 / §7.3 note: in heat the system looks for *intrinsically
    # higher* longevity than the stated wish (k<0 => exp(k dT) > 1 when hot)
    phys = PhysicalOperator(k=np.array([0.01, -0.04]))
    u = np.array([0.5, 0.9])
    adjusted_hot = phys.adjust_need(u, T=40.0, B=1.2)
    adjusted_ref = phys.adjust_need(u, T=25.0, B=1.0)
    assert adjusted_hot[1] > adjusted_ref[1]  # longevity need inflated in heat


def test_soap_mask_kills_perfume_a():
    # §8.4 numeric example: perfume A carries a soapy note (feature 3);
    # hospital trauma -> mask entry 0.0 -> score crushed "in the bud"
    A = np.array([
        [0.9, 0.3, 0.8],   # perfume A with strong soapy note
        [0.4, 0.8, 0.05],  # perfume B barely soapy
    ])
    mask = PsychologicalMask.from_trauma_profile(
        ["sillage", "longevity", "soapy"], suppress={"soapy": 0.0}
    )
    filtered = mask.apply(A)
    assert filtered[0, 2] == 0.0
    S = filtered @ np.array([0.5, 0.9, 1.0])
    S_nomask = A @ np.array([0.5, 0.9, 1.0])
    assert S[0] < 0.75 * S_nomask[0]  # severe drop regardless of other strengths


def test_mask_throttle_value():
    # §8.3: chlorine/detergent aversion -> 0.1 throttle (not removal)
    mask = PsychologicalMask.from_trauma_profile(["cold_aromatic", "sweet"], suppress={"cold_aromatic": 0.1})
    assert mask.as_vector().tolist() == [0.1, 1.0]


def test_synthesis_equation():
    # §8.4 boxed equation: S = (A ⊙ M_Psi) x (W_phys u)
    A = np.array([[0.9, 0.3], [0.4, 0.8]])
    m_psi = np.array([1.0, 1.0])
    phys = PhysicalOperator(k=np.array([0.0, 0.0]))  # neutral at reference
    S = synthesis_equation(A, m_psi, np.array([0.5, 0.9]), T=25.0, B=1.0, phys=phys)
    assert np.allclose(S, [0.72, 0.92])  # reduces to the base worked example


def test_null_space_projector_filters_forbidden_direction():
    # §8.5: P_Psi sends the forbidden (soapy) feature direction to the null
    # space; the physical layer transforms, the psychological layer filters.
    # S = P_Psi(A y_phys) realized as (A P_Psi) y_phys — associativity.
    P = NullSpaceProjector(forbidden_directions=np.array([0.0, 0.0, 1.0]))
    A = np.array([[0.9, 0.3, 0.8], [0.4, 0.8, 0.05]])
    y_phys = np.array([0.5, 0.9, 1.0])
    filtered_scores = A @ P(y_phys)          # S with the trauma projector applied
    assert filtered_scores.shape == (2,)
    # a pure soapy signal is annihilated
    assert P(np.array([0.0, 0.0, 5.0]))[2] == pytest.approx(0.0)
    # projector properties
    M = P.matrix()
    assert np.allclose(M @ M, M) and np.allclose(M, M.T)


def test_conditional_trauma_kronecker():
    # §8.6 (RY-3): cold-only trauma -> mask becomes a function of T;
    # interaction lives in V_Physical ⊗ V_Psychological
    c_T = np.array([0.4, 1.2])
    psi = np.array([0.0, 1.0])
    K = conditional_mask_kronecker(c_T, psi)
    assert K.shape == (4,)
    assert np.allclose(K, np.kron(c_T, psi))  # zero-removal preserved in product space
