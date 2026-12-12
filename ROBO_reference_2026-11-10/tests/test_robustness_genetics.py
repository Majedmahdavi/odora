"""§12 — robustness/normalization; §8.7+§13.1 — genetics hard constraint."""

import numpy as np
import pytest

from scent_matrix.robustness import ridge_regularize, clip_outliers, huber_loss, Normalizer
from scent_matrix.genetics import GeneticConstraint
from scent_matrix.projection import orthogonal_projection_matrix


def test_clip_outliers_never_edits_raw_data():
    # §12.1: outlier answers clamped on the model input side only
    raw = np.array([-3.0, 0.4, 12.0])
    clipped = clip_outliers(raw)
    assert clipped.tolist() == [0.0, 0.4, 1.0]
    assert raw.tolist() == [-3.0, 0.4, 12.0]  # raw preserved


def test_ridge_saves_singular_projection():
    # near-dependent catalog: plain (A^T A)^{-1} explodes; ridge keeps it sane
    rng = np.random.default_rng(14)
    base = rng.random((6, 2))
    A = np.column_stack([base, base[:, 0] + 1e-8 * rng.random(6)])  # collinear col
    with pytest.raises(np.linalg.LinAlgError):
        np.linalg.inv(A.T @ A)
    P = orthogonal_projection_matrix(A, ridge=1e-6)
    assert np.allclose(P @ P, P, atol=1e-4)


def test_ridge_regularize_adds_lambda_identity():
    M = np.eye(3) * 2
    out = ridge_regularize(M, lam=0.5)
    assert np.allclose(np.diag(out), 2.5)


def test_huber_loss_quadratic_then_linear():
    r = np.array([0.1, 5.0])
    losses = huber_loss(r, delta=1.0)
    assert losses[0] == pytest.approx(0.5 * 0.1**2)
    assert losses[1] == pytest.approx(1.0 * (5.0 - 0.5))


def test_normalizer_registry():
    n = Normalizer(ref_min=[35.0, 0.0], ref_max=[40.0, 1.0])
    z = n([37.5, 0.5])
    assert z.tolist() == [0.5, 0.5]
    assert n.inverse(z).tolist() == [37.5, 0.5]
    with pytest.raises(ValueError):
        Normalizer([1.0, 0.0], [1.0, 1.0])


def test_genetic_constraint_hard_removal():
    # §8.7 / part2 §13.1: sensitivity -> hard removal (zero), not soft score
    gc = GeneticConstraint.from_allergies(
        ["linalool_notes", "vanilla", "woody"], allergic_to=["linalool_notes"]
    )
    A = np.array([[0.9, 0.2, 0.1], [0.1, 0.8, 0.5]])
    out = gc.apply_to_features(A)
    assert out[0, 0] == 0.0     # forbidden feature annihilated
    assert out[1, 2] == 0.5     # others untouched


def test_genetic_constraint_removes_containing_perfumes():
    gc = GeneticConstraint.from_allergies(["a", "b"], allergic_to=["b"])
    A = np.array([[0.1, 0.0], [0.2, 0.7], [0.3, 0.0]])
    mol = np.array([[0.5, 0.0], [0.1, 0.4], [0.2, 0.0]])
    keep = gc.filter_perfumes(A, molecule_matrix=mol, allergic_molecules=["b"], molecule_names=["a", "b"])
    assert keep.tolist() == [True, False, True]


def test_genetic_entries_must_be_binary():
    with pytest.raises(ValueError):
        GeneticConstraint([0.5, 1.0])
