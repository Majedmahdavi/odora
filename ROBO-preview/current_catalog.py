"""Read existing Odora records without changing site data."""

import json
from pathlib import Path
import re
import unicodedata

import numpy as np


ROOT = Path(__file__).resolve().parents[1]


def records():
    result = []
    source = (ROOT / "src/js/data/perfumes.js").read_text("utf-8")
    families = ["woody", "citrus", "floral", "sweet", "spicy", "oud", "aquatic"]
    for line in source.splitlines():
        match = re.fullmatch(r"\s*p\((.*)\),?", line)
        if match:
            values = json.loads("[" + match[1] + "]")
            result.append(dict(id=values[0], name=values[1], brand=values[2], gender=values[3],
                               families=dict(zip(families, values[4]))))
    for file in ("library-picks.json", "library-rest.json"):
        result.extend(json.loads((ROOT / "src/js/data" / file).read_text("utf-8")))
    unique = {}
    for row in result:
        unique.setdefault(row["id"], row)
    return list(unique.values())


def key(name):
    normalized = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", normalized.lower())


def align(engine):
    rows = records()
    chain = engine["chain"]
    by_name = {key(name): index for index, name in enumerate(chain.perfume_names)}
    data = []
    exact = 0
    # Explicit fallback directions for records without an exact reference name.
    # Oud is approximated by woody. Other unsupported accord columns stay zero.
    mapping = {"woody": "woody", "citrus": "citrus", "floral": "floral",
               "sweet": "sweet", "spicy": "spicy", "oud": "woody", "aquatic": "aquatic"}
    for row in rows:
        name = row["name"] + " — " + row["brand"]
        index = by_name.get(key(name))
        if index is not None:
            vector = chain.A[index].copy()
            exact += 1
        else:
            vector = np.zeros(len(chain.feature_names))
            for family, target in mapping.items():
                j = chain.feature_names.index(target)
                vector[j] = max(vector[j], row["families"].get(family, 0) / 5)
            total = vector.sum()
            if total:
                vector /= total
        data.append(vector)
    chain.A = np.stack(data)
    chain.perfume_names = [r["name"] + " — " + r["brand"] for r in rows]
    return rows, {"records":len(rows), "exact_reference_vectors":exact,
                  "seven_family_fallback":len(rows)-exact}
