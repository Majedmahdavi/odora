"""Part 2 §12 — Category theory & CQL as the data-integration substrate
(experimental module, investor-gated per BZ-1/BZ-2).

Each knowledge domain (chemistry, psychology, genetics) is modeled as a
category; the inter-domain maps (psyche->hormone, sense->perfume) are
functors; adding the trauma component is a natural transformation — a
morphism acting on outputs without touching the base structure (exactly
what the block-diagonal F_total guarantees at the linear-algebra level).
CQL (Categorical Query Language, categoricaldata.net) then provides
functorial data migration: when one domain's database changes, the whole
system updates automatically without losing logical consistency.

This module generates the CQL artifacts (schema + instance CSVs) from the
project's live datasets, so the migration can be executed with
``java -jar tools/cql.jar``.  Generating artifacts is data plumbing — the
lab's warning against "gratuitous complexity" (§12.4) is respected by
keeping this an explicit, optional export step.
"""

from __future__ import annotations

import csv
import os
from dataclasses import dataclass

__all__ = ["CQLSchemaExporter", "CATEGORIES"]


# the project's knowledge domains as categories, with their signature
# entities (objects) and inter-domain functors (§12.1)
CATEGORIES = {
    "Chemistry": ["Molecule", "FunctionalGroup", "Formulation", "Concentration"],
    "Psychology": ["TraumaProfile", "PsychState", "MaskEntry"],
    "Biology": ["BioState", "Hormone"],
    "Perfume": ["Perfume", "Feature", "Value"],
}
FUNCTORS = [
    # (source category, target category, map description)
    ("Psychology", "Biology", "HormoneBridge: PsychState -> Hormone (Delta h = T Psi)"),
    ("Chemistry", "Perfume", "FormulationFunctor: Formulation -> Perfume (feature embedding)"),
    ("Biology", "Perfume", "AffinityFunctor: BioState x Formulation -> E score"),
]
NATURAL_TRANSFORMATIONS = [
    "TraumaMask: acts on Perfume scores (A ⊙ M_Psi) without altering the base structure",
]


@dataclass
class CQLSchemaExporter:
    """Emit a CQL schema and instance CSVs for functorial data migration."""

    out_dir: str

    def __post_init__(self):
        os.makedirs(self.out_dir, exist_ok=True)
        os.makedirs(os.path.join(self.out_dir, "instances"), exist_ok=True)

    def write_schema(self) -> str:
        lines = [
            "// Scent-Matrix Synthesis — CQL schema (generated)",
            "// Categories = knowledge domains; functors = inter-domain maps;",
            "// natural transformations = additive components like the trauma mask.",
        ]
        for cat, entities in CATEGORIES.items():
            lines.append(f"// category {cat}")
            for e in entities:
                lines.append(f"entity {e}")
        for src, dst, desc in FUNCTORS:
            safe = desc.split(":")[0].strip()
            lines.append(f"// functor {safe} : {src} -> {dst}   // {desc}")
        for nt in NATURAL_TRANSFORMATIONS:
            lines.append(f"// natural transformation: {nt}")
        path = os.path.join(self.out_dir, "scent_matrix_schema.cql")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
        return path

    def write_instance(self, name: str, header: list[str], rows: list[list]) -> str:
        path = os.path.join(self.out_dir, "instances", f"{name}.csv")
        with open(path, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            w.writerows(rows)
        return path

    def export_catalog(self, A, perfume_names, feature_names) -> list[str]:
        """Perfume category instance: Value(perfume, feature, v)."""
        paths = [self.write_instance("Perfume", ["perfume_id", "name"], [[i, n] for i, n in enumerate(perfume_names)])]
        paths.append(self.write_instance("Feature", ["feature_id", "name"], [[j, f] for j, f in enumerate(feature_names)]))
        rows = [
            [i, j, float(A[i][j])]
            for i in range(len(perfume_names))
            for j in range(len(feature_names))
        ]
        paths.append(self.write_instance("Value", ["perfume_id", "feature_id", "value"], rows))
        return paths
