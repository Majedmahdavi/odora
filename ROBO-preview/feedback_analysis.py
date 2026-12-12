"""Summarize randomized local pilot arms from SQLite without exporting identities."""

import argparse
from collections import defaultdict
from contextlib import closing
import json
from pathlib import Path
import sqlite3

import numpy as np


def summarize(database, outcome):
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        events = [(kind, json.loads(raw)) for kind, raw in db.execute(
            "SELECT kind,payload FROM events WHERE kind IN ('recommendation','feedback')")]
    # Keep users and outcomes within the same matcher version. Each user
    # contributes one average regardless of how many perfumes they rated.
    arms = defaultdict(set)
    ratings = defaultdict(lambda: defaultdict(list))
    for kind, record in events:
        key = record["version"], record["arm"]
        if kind == "recommendation":
            arms[key].add(record["user"])
        elif record["outcome"] == outcome:
            ratings[key][record["user"]].append(record["score"])
    reports = {}
    for version in sorted({key[0] for key in arms}):
        groups = {}
        averages = {}
        for arm in ("profile", "content"):
            key = version, arm
            exposed = arms[key]
            means = np.array([np.mean(scores) for user, scores in ratings[key].items() if user in exposed])
            averages[arm] = means
            groups[arm] = {"exposed_users": len(exposed), "respondents": len(means),
                           "response_rate": len(means)/len(exposed) if exposed else None,
                           "mean_per_respondent": float(means.mean()) if len(means) else None}
        diff = None
        if all(len(sample) >= 2 for sample in averages.values()):
            rng = np.random.default_rng(20261127)
            contrasts = [rng.choice(averages["profile"], len(averages["profile"])).mean()
                         - rng.choice(averages["content"], len(averages["content"])).mean()
                         for _ in range(2000)]
            diff = {"estimate": float(averages["profile"].mean() - averages["content"].mean()),
                    "bootstrap_95": np.quantile(contrasts, [.025, .975]).tolist()}
        reports[version] = {"arms": groups, "difference_among_respondents": diff}
    return {"outcome": outcome, "versions": reports,
            "interpretation": "Descriptive pilot results among respondents. Track response rates and assess selection bias."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("database", type=Path)
    parser.add_argument("--outcome", choices=["after_smell", "after_wear"], default="after_wear")
    args = parser.parse_args()
    print(json.dumps(summarize(args.database, args.outcome), indent=2))
