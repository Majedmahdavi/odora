"""Build local data-quality artifacts from the supplied ROBO and Odora snapshots."""

import argparse
import csv
import json
import re
import unicodedata
from collections import Counter
from functools import cache
from pathlib import Path

import numpy as np
from scent_matrix.genetics import GeneticConstraint
from scent_matrix.tensor_layer import ContextTensor

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
REF = ROOT / "ROBO_reference_2026-11-10"
DATA = REF / "data"
ODORA = ROOT / "src/js/data"


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        yield from csv.DictReader(file)


def save_csv(name, rows):
    with (OUT / name).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def avoidance():
    bound = {r["trauma_type_id"] for r in records(DATA / "ds_e2_trauma_mask_seed.csv")}
    rows = [
        {"selection": r["trauma_type_id"], "label": r["name_fa"],
         "status": "uncalibrated_seed" if r["trauma_type_id"] in bound else "N/A_pending_measurement"}
        for r in records(DATA / "ds_e1_trauma_vocabulary.csv")
    ]
    save_csv("avoidance.csv", rows)
    return dict(Counter(r["status"] for r in rows))


def allergen_audit():
    note_map = json.loads((ODORA / "allergenMap.json").read_text("utf-8"))
    note_map.pop("_README", None)
    keys = sorted(note_map, key=len, reverse=True)
    molecules = sorted({x for values in note_map.values() for x in values})

    @cache
    def matched(note):
        ascii_note = unicodedata.normalize("NFKD", note).encode("ascii", "ignore").decode().lower()
        slug = re.sub(r"[^a-z0-9]+", "-", ascii_note).strip("-")
        if slug in note_map:
            return slug
        return next((key for key in keys if f"-{key}-" in f"-{slug}-"), None)

    urls = {r["perfume_id"]: r["source_url"] for r in records(DATA / "ds_a1_catalog.csv")}
    raw = {r["URL"]: r for r in records(DATA / "raw/parfumo_data_clean.csv")}
    rows, indicators = [], []
    for perfume in records(DATA / "ds_a3_matrix_A_wide.csv"):
        pid = perfume["perfume_id"]
        source = raw[urls[pid]]
        notes = {n.strip() for field in ("Top_Notes", "Middle_Notes", "Base_Notes")
                 for n in source[field].split(",") if n.strip() not in ("", "NA")}
        matches = sorted({key for note in notes if (key := matched(note))})
        inferred = {x for key in matches for x in note_map[key]}
        state = "inferred" if inferred else "unknown"
        rows.append({"perfume_id": pid, "status": state, "note_count": len(notes),
                     "matched_note_keys": "|".join(matches),
                     "inferred_ids": "|".join(sorted(inferred))})
        indicators.append([x in inferred for x in molecules])
    save_csv("catalog-note-signals.csv", rows)
    A = np.asarray(indicators, dtype=bool)
    blocked = ["limonene"]
    constraint = GeneticConstraint.from_allergies(molecules, blocked)
    kept = constraint.filter_perfumes(A, A, blocked, molecules)
    assert np.array_equal(~kept, A[:, molecules.index("limonene")])
    return {"scored_catalog": len(rows), "raw_note_pyramids": sum(r["note_count"] > 0 for r in rows),
            "with_inferred_signal": sum(A.any(axis=1)).item(), "limonene_flagged": int((~kept).sum()),
            "label_verified": 0, "unknown_policy": "No inference provides no ingredient clearance."}


def context():
    rows = []
    for filename in ("library-picks.json", "library-rest.json"):
        rows.extend(json.loads((ODORA / filename).read_text("utf-8")))
    labels = sorted({o for r in rows for o in r["occasion"]})
    families = sorted(rows[0]["families"])
    features = np.array([[r["families"][f] for f in families] for r in rows])
    exposure = np.array([[o in r["occasion"] for o in labels] for r in rows])
    tensor = ContextTensor(features[:, :, None] * exposure[:, None, :], labels)
    # An exact canonical polyadic decomposition by context and feature.
    # This deterministic upper bound measures storage reconstruction only.
    size, width, contexts = tensor.data.shape
    ncomponents = width * contexts
    items = tensor.data.reshape(size, ncomponents)
    feature_factor = np.repeat(np.eye(width), contexts, axis=1)
    context_factor = np.tile(np.eye(contexts), (1, width))
    rebuilt = np.einsum("ir,jr,kr->ijk", items, feature_factor, context_factor)
    full_error = np.linalg.norm(rebuilt - tensor.data) / np.linalg.norm(tensor.data)
    # Compress separately along each observed context page by truncated SVD;
    # a context-specific right factor and one-hot context column form CP terms.
    decompositions = [np.linalg.svd(tensor.data[:, :, j], full_matrices=False)
                      for j in range(contexts)]
    errors = []
    for rank in range(1, width + 1):
        residual = sum(np.sum(singular[rank:] ** 2) for _, singular, _ in decompositions)
        error = float(np.sqrt(residual) / np.linalg.norm(tensor.data))
        errors.append({"components_at_most": rank * contexts, "relative_error": error})
        if error < 0.15:
            break
    left = np.column_stack([u[:, :rank] * s[:rank] for u,s,_ in decompositions])
    right = np.column_stack([vt[:rank, :].T for _,_,vt in decompositions])
    slots = np.repeat(np.eye(contexts), rank, axis=1)
    approx = np.einsum("ir,jr,kr->ijk", left, right, slots)
    assert np.isclose(np.linalg.norm(tensor.data - approx) / np.linalg.norm(tensor.data), error)
    np.savez_compressed(OUT / "occasion-tensor.npz", values=tensor.data,
                        cp_perfume=left, cp_feature=right, cp_occasion=slots,
                        perfume_ids=[r["id"] for r in rows], features=families, occasions=labels,
                        seasons=[r["season"] for r in rows])
    return {"shape": list(tensor.data.shape), "labels": labels, "seasons": dict(Counter(r["season"] for r in rows)),
            "cp_error_by_component_bound": errors, "exact_cp_error": float(full_error),
            "provenance": "Existing Odora library tags and seven family scores; suitability proxy, not context-specific wearer measurements."}


def calibration(path):
    total, complete = 0, []
    for r in records(path):
        total += 1
        try:
            case = [float(r[k]) for k in ("temp_c", "body_type", "served_score_S", "feedback_likert_0_10")]
        except (KeyError, ValueError, TypeError):
            continue
        if np.isfinite(case).all() and 0 <= case[1] <= 2 and 0 <= case[3] <= 10:
            complete.append(case)
    # Warm observations must vary in B because the interaction is zero on the cold branch.
    warm = [b for t, b, *_ in complete if t > 25]
    cold = sum(t <= 25 for t, *_ in complete)
    design = np.array([[1, t-25, max(t-25, 0), max(t-25, 0)*(b-1)] for t,b,*_ in complete])
    rank = int(np.linalg.matrix_rank(design)) if complete else 0
    return {"rows": total, "complete_rows": len(complete), "cold_or_ref": cold, "warm": len(warm),
            "design_rank_of_four": rank, "passes_input_screen": bool(len(complete) >= 100 and cold and
                    len(set(warm)) > 1 and rank == 4),
            "purpose": "Necessary data checks for a subsequent fit; predictive validity needs held-out observations."}


def correct_reference():
    source = (REF / "docs/03_DATA_REQUIREMENTS.md").read_text("utf-8")
    citation = "Fialová J, Roberts SC, Havlíček J (2016). Consumption of garlic positively affects hedonic perception of axillary body odour. Appetite 97, 8–15. https://doi.org/10.1016/j.appet.2015.11.001"
    source, count = re.subn(r"Fialová,? J\.?[,]? et al\. \(2016\)\. \*?Living together: Shared diet and its effect on body odor\.\*? \*?Chemical Senses\*?", citation, source)
    # Keep the historical correction note distinct from the operative citations.
    lines = source.splitlines()
    for i, line in enumerate(lines):
        if "کشف ممیزی داده" in line and "26551789" in line:
            lines[i] = "مقالهٔ رژیم و بوی بدن برای مصرف سیر تأیید شد. این مطالعه ضرایب ترجیح عطر برای رژیم یا فعالیت را اندازه نگرفت. [PubMed](https://pubmed.ncbi.nlm.nih.gov/26551789/)"
    corrected = "\n".join(lines).replace("رژیم مشترک و بوی بدن", "مصرف سیر و ادراک بوی بدن") + "\n"
    assert "Living together: Shared diet" not in corrected and count >= 3
    (OUT / "03_DATA_REQUIREMENTS.corrected.md").write_text(corrected, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--feedback", type=Path, default=DATA / "ds_f2_satisfaction_stub.csv")
    args = parser.parse_args()
    correct_reference()
    report = {"avoidance": avoidance(), "allergens": allergen_audit(),
              "context": context(), "temperature_calibration": calibration(args.feedback)}
    result = json.dumps(report, indent=2)
    (OUT / "report.json").write_text(result, encoding="utf-8")
    print(result)
