"""§12.5 — interpretability + part 2 §12 — CQL export."""

import numpy as np
import pytest

from scent_matrix.interpret import explain_score, explain_ranking
from scent_matrix.cql_export import CQLSchemaExporter, CATEGORIES, FUNCTORS


def test_score_decomposition_sums_to_total():
    A = np.array([[0.9, 0.3], [0.4, 0.8]])
    u = np.array([0.5, 0.9])
    exp = explain_score(A[0], u, feature_names=["sillage", "longevity"])
    assert exp["total"] == pytest.approx(0.72)
    assert exp["parts"][0]["contribution"] + exp["parts"][1]["contribution"] == pytest.approx(0.72)


def test_explanation_names_features():
    exp = explain_score(np.array([0.1, 0.9]), np.array([0.2, 0.8]), feature_names=["a", "b"])
    assert exp["parts"][0]["feature"] == "b"  # dominant contributor first


def test_ranking_explains_top_pick():
    A = np.array([[0.9, 0.2], [0.3, 0.8]])
    out = explain_ranking(A, np.array([0.9, 0.1]), perfume_names=["citrus", "woody"],
                          feature_names=["cool", "sweet"])
    assert out[0]["perfume"] == "citrus"
    assert out[0]["explanation"]["total"] == pytest.approx(0.83)


# -- CQL ---------------------------------------------------------------------

def test_cql_schema_written(tmp_path):
    exp = CQLSchemaExporter(out_dir=str(tmp_path / "cql"))
    path = exp.write_schema()
    text = open(path, encoding="utf-8").read()
    for cat in CATEGORIES:
        assert f"category {cat}" in text
    for src, dst, _ in FUNCTORS:
        assert f"{src} -> {dst}" in text
    assert "natural transformation" in text  # trauma mask as natural transformation


def test_cql_catalog_instance(tmp_path):
    exp = CQLSchemaExporter(out_dir=str(tmp_path / "cql"))
    A = np.array([[0.9, 0.2], [0.3, 0.8]])
    paths = exp.export_catalog(A, ["p1", "p2"], ["cool", "sweet"])
    values = [p for p in paths if p.endswith("Value.csv")][0]
    import csv

    rows = list(csv.reader(open(values, encoding="utf-8")))
    assert rows[0] == ["perfume_id", "feature_id", "value"]
    assert len(rows) - 1 == 4  # 2 perfumes x 2 features
