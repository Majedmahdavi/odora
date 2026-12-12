"""§14 — end-to-end operator chain + three-layer architecture (part 2 §5)."""

import numpy as np
import pytest

from scent_matrix.context import PhysicalOperator, PsychologicalMask
from scent_matrix.coupling import FTotal, PhysicalBlock, PsychologicalBlock
from scent_matrix.pipeline import OperatorChain
from scent_matrix.robustness import Normalizer
from scent_matrix.temperature import ExponentialEvaporation


@pytest.fixture
def catalog():
    rng = np.random.default_rng(42)
    n, m = 12, 5
    A = rng.random((n, m))
    A[:, 4] = np.clip(A[:, 0] * 0.1 + 0.05, 0, 1)  # weak fifth feature
    return A


@pytest.fixture
def chain(catalog):
    A = catalog
    feature_names = ["sillage", "longevity", "spice", "sweet", "powder"]
    perfume_names = [f"perfume_{i + 1}" for i in range(A.shape[0])]
    F = FTotal(
        b_phys=PhysicalBlock(alpha=0.5, beta=0.2),
        b_psych=PsychologicalBlock(diag=[1.0, 0.8, 0.6, 0.9, 0.7]),
    )
    phys = PhysicalOperator(k=np.array([0.01, -0.02, 0.0, 0.005, -0.004]))
    mask = PsychologicalMask(np.ones(5))
    need_norm = Normalizer(np.zeros(5), np.ones(5))
    ctx_norm = Normalizer(np.zeros(7), np.ones(7))
    evap = ExponentialEvaporation(
        anchors_T=[25.0, 40.0],
        anchors_c=np.stack([np.ones(5), np.array([1.5, 0.5, 1.0, 1.2, 0.9])]),
    )
    return OperatorChain(
        A=A, feature_names=feature_names, perfume_names=perfume_names,
        F_total=F, phys=phys, mask=mask, need_normalizer=need_norm,
        context_normalizer=ctx_norm, evaporation=evap,
    )


def test_chain_runs_all_steps(chain):
    u = np.array([0.6, 0.5, 0.4, 0.3, 0.2])
    ctx = np.array([0.9, 0.4, 0.5, 0.5, 0.5, 0.5, 0.5])
    res = chain.run(u, T_env=30.0, B_type=1.1, raw_context=ctx)
    trace_keys = list(res.step_trace.keys())
    for expected in [
        "step1_2_x_normalized", "step4_t", "step5_u_adjusted", "step6_AT",
        "step7_A_filtered", "step10_S", "step11_cosine_similarities",
    ]:
        assert expected in trace_keys
    assert res.S.shape == (chain.A.shape[0],)
    assert len(res.ranking) == chain.A.shape[0]
    scores = [r["score"] for r in res.ranking]
    assert scores == sorted(scores, reverse=True)
    assert res.custom_formulation.shape == (chain.A.shape[1],)
    assert res.nearest_achievable is not None


def test_normalization_inside_chain(chain):
    # step 2: everything into [0,1] — feed out-of-range raws
    u = np.array([0.5, 0.5, 0.2, 1.5, -2.0])
    res = chain.run(u, T_env=25.0, B_type=1.0)
    assert np.all(res.step_trace["step1_2_u_normalized"] >= 0)
    assert np.all(res.step_trace["step1_2_u_normalized"] <= 1)


def test_ftotal_coupling_applied(chain):
    # step 4: trauma slot isolated from the coupled physical pair
    x = np.array([0.9, 0.1, 0.5, 0.5, 0.5, 0.5, 0.5])
    t = chain.F_total(x)
    assert t[0] != x[0]  # coupling mixed T_e/T_b
    assert t[2:] == pytest.approx(np.array([0.5, 0.4, 0.3, 0.45, 0.35]))


def test_temperature_step_changes_catalog(chain):
    u = np.full(5, 0.3)
    res25 = chain.run(u, T_env=25.0, B_type=1.0)
    res40 = chain.run(u, T_env=40.0, B_type=1.0)
    assert not np.allclose(res25.step_trace["step6_AT"], res40.step_trace["step6_AT"])


def test_mask_and_spectral_steps(chain):
    chain.mask = PsychologicalMask(np.array([1.0, 1.0, 1.0, 0.0, 1.0]))  # trauma: sweet=0
    u = np.full(5, 0.4)
    res = chain.run(u, T_env=25.0, B_type=1.0)
    assert np.all(res.step_trace["step7_A_filtered"][:, 3] == 0.0)  # masked in the bud
    assert res.step_trace["step9_rank_used"] >= 1


def test_chembio_optional_layer(chain, catalog):
    from scent_matrix.chembio import AffinityMatrix, HormoneBridge

    chain.use_chembio = True
    chain.chembio = {
        "M": AffinityMatrix(np.array([[0.5, 0.2], [0.1, 0.4]]), bio_names=["cortisol", "ph"]),
        "F_mol": np.array([[0.3, 0.4], [0.6, 0.1]] * (catalog.shape[0] // 2)),
        "bridge": HormoneBridge(np.array([[0.3], [0.1]])),
        "h_base": np.array([0.5, 0.5]),
    }
    u = np.full(5, 0.4)
    res = chain.run(u, T_env=25.0, B_type=1.0, Psi_trauma=[0.8])
    assert res.E is not None
    assert res.E.shape == (catalog.shape[0],)
    assert "step8_E" in res.step_trace


def test_three_layer_reading(chain):
    # part 2 §5: layer 1 converts to bio state (F_total + bridge), layer 2
    # filters the matrix (mask/A(T)/genetics), layer 3 scores (S and E).
    u = np.full(5, 0.4)
    ctx = np.full(7, 0.4)
    res = chain.run(u, T_env=25.0, B_type=1.0, raw_context=ctx)
    assert "step4_t" in res.step_trace        # layer 1: converter
    assert "step7_A_filtered" in res.step_trace  # layer 2: filter
    assert "step10_S" in res.step_trace       # layer 3: scoring


def test_projection_with_raw_perfume_space_point(chain):
    # §3.4 branch: a raw user point in R^n projected onto the catalog
    # subspace — the "nearest achievable" recommendation path.
    rng = np.random.default_rng(77)
    raw_point = rng.random(chain.A.shape[0])
    u = np.full(5, 0.4)
    res = chain.run(u, T_env=25.0, B_type=1.0, raw_perfume_space_point=raw_point)
    na = res.nearest_achievable
    assert na["space"] == "perfume"
    assert na["projected_point"].shape == (chain.A.shape[0],)
    assert 0 <= na["perfume_index"] < chain.A.shape[0]


def test_collision_warning_surfaced(chain):
    # §4.4: duplicated perfume rows must raise the data-team warning
    chain.A = np.vstack([chain.A, chain.A[0]])
    chain.perfume_names = [f"p{i}" for i in range(chain.A.shape[0])]
    u = np.full(5, 0.4)
    res = chain.run(u, T_env=25.0, B_type=1.0)
    assert any("distinguishing features" in w for w in res.warnings)


def test_step3_embeddings_wired_from_raw_modalities(chain):
    # §14 step 3: raw sensory (f, c) and bio inputs flow through M_S / M_B
    # inside the chain — no manual pre-computation.
    from scent_matrix.cross_modal import SensoryEmbedding, MetabolicEmbedding

    chain.M_S = SensoryEmbedding(np.array([[0.5, 0.2], [0.1, 0.4], [0.3, 0.3], [0.2, 0.1], [0.1, 0.2]]))
    chain.M_B = MetabolicEmbedding(np.array([[0.4], [0.1], [0.2], [0.3], [0.1]]), ["skin_ph"])
    res = chain.run(T_env=25.0, B_type=1.0, sensory_input=(0.8, 0.4), bio_input=[0.6])
    assert res.step_trace["step3_embeddings_used"] == {"sensory": True, "metabolic": True}
    assert np.all(res.step_trace["step1_2_u_normalized"] >= 0)


def test_step13_calibrate_recovers_alpha(chain):
    # §14 step 13 runnable: synthetic users scored with alpha*=0.9; the
    # chain's gradient-descent calibration lands near it.  L_final wires the
    # block form S = A (L F_total x) so the coupling coefficient drives S.
    rng_l = np.random.default_rng(3)
    chain.L_final = rng_l.random((5, 7)) * 0.2
    alpha_true = 0.9
    rng = np.random.default_rng(55)
    samples = []
    for _ in range(5):
        u = rng.random(5)
        T = float(rng.uniform(25, 35))
        B = float(rng.uniform(0.8, 1.2))
        ctx = rng.random(7)
        # realized satisfaction generated with the true coupling
        chain.F_total.b_phys.coupling.alpha = alpha_true
        realized = chain.run(u, T_env=T, B_type=B, raw_context=ctx, with_projection=False).S
        samples.append({"u_raw": u, "T_env": T, "B_type": B, "raw_context": ctx, "realized_S": realized})
    out = chain.calibrate(samples, theta0=np.array([0.2, 0.2]), lr=0.1, max_steps=150)
    assert abs(out["tuned"]["alpha"] - alpha_true) < 0.15
    assert out["final_loss"] < out["history"][0]
