"""§11.7 / part2 §10 — manifold learning; §12.3–12.4 — psychometrics."""

import numpy as np
import pytest

from scent_matrix.manifold import paired_manifold_embedding, ChemPsychTranslator
from scent_matrix.psychometrics import likert_mean, semantic_differential, qualitative_matrix, QUALITATIVE_MAPPING


def test_likert_mean_normalized_with_std():
    # §12.3: population rates "blue <-> coolness" 0..10; mean (+std) = entry
    out = likert_mean([8, 8, 8, 8])
    assert out["value"] == pytest.approx(0.8)
    assert out["std"] == pytest.approx(0.0)
    assert out["n"] == 4


def test_semantic_differential_anchors():
    out = semantic_differential("warm", "cool", [2, 4])
    assert out["anchors"] == ("warm", "cool")
    assert out["value"] == pytest.approx(0.3)


def test_qualitative_matrix_matches_doc_table():
    # §12.4 verbatim: calm/energy/hospital-trauma x spicy/sweet/powdery
    M = qualitative_matrix(["spicy", "sweet", "powdery"])
    assert M.shape == (3, 3)
    assert M[0].tolist() == [0.1, 0.4, 0.8]   # calm
    assert M[1].tolist() == [0.9, 0.2, 0.1]   # energy
    assert M[2].tolist() == [0.7, 0.0, 0.5]   # hospital trauma (metallic/antiseptic)
    assert np.all((M >= 0) & (M <= 1))


def test_manifold_embedding_lowers_dimension():
    # paired psych|bio rows embed into the latent space (§11.7)
    rng = np.random.default_rng(33)
    latent = rng.random((60, 1))
    X = np.hstack([latent + 0.02 * rng.random((60, 3)), 2 * latent + 0.02 * rng.random((60, 3))])
    emb = paired_manifold_embedding(X, n_components=2)
    assert emb.shape == (60, 2)


def test_translator_predicts_bio_from_psych():
    # the §11.7 example: trauma level predicts cortisol (translator between
    # chemistry and psychology learned from data)
    rng = np.random.default_rng(34)
    n = 80
        # ground-truth coupling: cortisol = 0.8 * trauma + noise
    trauma = rng.random((n, 1))
    cortisol = 0.8 * trauma + 0.02 * rng.standard_normal((n, 1))
    sebum = 0.1 * trauma + 0.02 * rng.standard_normal((n, 1))
    Psi = np.hstack([trauma, rng.random((n, 2))])           # psych profile
    h = np.hstack([cortisol, sebum])                        # bio state
    tr = ChemPsychTranslator(n_components=2, n_neighbors=8).fit(Psi, h)
    pred = tr.predict_bio(Psi[:10])
    assert pred.shape == (10, 2)
    # cortisol prediction must track the true coupling
    assert np.corrcoef(pred[:, 0], cortisol[:10].ravel())[0, 1] > 0.8
