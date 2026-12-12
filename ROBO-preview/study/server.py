"""Loopback-only study preview. Database records are local pilot data."""

import argparse
import csv
import hashlib
import io
import json
import math
import random
import secrets
import sqlite3
import sys
from contextlib import closing
from copy import copy
from datetime import date, datetime, timezone
from functools import cached_property
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from uuid import UUID, uuid4

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "ROBO-preview"), str(ROOT / "ROBO_reference_2026-11-10" / "src")]
from profile_preview import DATA, ProfilePreview, read_rows

SCHEMAS = {"c2": "ds_c2_response_schema_stub.csv", "c3": "ds_c3_response_schema_stub.csv"}
VERSION = "robo-current-catalog-v3"


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def identifier(value):
    return str(UUID(value, version=None))


def rating(value):
    if type(value) is not int or not 0 <= value <= 10:
        raise ValueError("امتیاز باید عددی صحیح از صفر تا ده باشد.")
    return value


class Study:
    def __init__(self, database):
        self.database = database
        self.stimuli = read_rows("ds_c2_psychophysics_testdef.csv")
        self.items = read_rows("ds_c3_likert_itembank.csv")
        self.questions = read_rows("ds_c6_response_scales.csv")
        self.avoidances = read_rows("ds_e5_checkbox_binding.csv")
        from current_catalog import records
        catalog_rows = records()
        self.perfume_ids = [row["id"] for row in catalog_rows]
        # Shrink community ratings towards the reference midpoint for sparse items.
        self.popularity = []
        for row in catalog_rows:
            count = float(row.get("votes") or 0)
            rating_value = float(row.get("rating") or 5)
            self.popularity.append((count * rating_value + 50 * 5) / (count + 50))
        self.accords = {row["name_en"]: row["name_fa"] for row in read_rows("ds_a2_features.csv")
                        if row["category"] == "perceptual" and row["status"].startswith("active")}
        with closing(sqlite3.connect(database)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS events (
                kind TEXT, id TEXT, payload TEXT, PRIMARY KEY (kind, id))""")

    @cached_property
    def model(self):
        return ProfilePreview()

    def store(self, kind, key, payload):
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("INSERT OR IGNORE INTO events VALUES (?, ?, ?)",
                       (kind, key, json.dumps(payload, ensure_ascii=False)))

    def fetch(self, kind, key):
        with closing(sqlite3.connect(self.database)) as db:
            row = db.execute("SELECT payload FROM events WHERE kind=? AND id=?", (kind, key)).fetchone()
        return json.loads(row[0]) if row else None

    def session(self, user):
        session = str(uuid4())
        seed = secrets.randbits(32)
        order = [row["stimulus_id"] for row in self.stimuli]
        random.Random(seed).shuffle(order)
        self.store("session", session, {"user": identifier(user), "seed": seed, "order": order})
        stimuli = {row["stimulus_id"]: row for row in self.stimuli}
        return {"id": session, "stimuli": [stimuli[id_] for id_ in order], "items": self.items}

    def instruments(self, payload, kind):
        session_id = identifier(payload["session"])
        session = self.fetch("session", session_id)
        if not session:
            raise ValueError("جلسه یافت نشد.")
        if kind == "c2":
            index = payload["index"]
            if type(index) is not int or not 0 <= index < len(self.stimuli):
                raise ValueError("شمارهٔ محرک نامعتبر است.")
            item = next(row for row in self.stimuli if row["stimulus_id"] == session["order"][index])
            rt = payload["rt"]
            accord = payload["accord"]
            if type(rt) is not int or rt < 0 or accord not in self.accords:
                raise ValueError("زمان پاسخ یا خانوادهٔ بویایی نامعتبر است.")
            common = dict(session_id=session_id, user_id=session["user"], trial_index=index + 1,
                          modality=item["modality"], reaction_time_ms=rt,
                          stimulus_params_json=json.dumps({item["param"]: float(item["value_raw"])}),
                          stimulus_norm_json=json.dumps({"value": float(item["value_norm"])}),
                          context_randomization_seed=session["seed"],
                          source_name="ROBO local preview", retrieval_date=date.today().isoformat())
            rows = [dict(common, response_type="odor_analog_rating", response_value=rating(payload["score"])),
                    dict(common, response_type="matched_accord", response_value=accord)]
            key = f"{session_id}:{index}"
        else:
            item = next((row for row in self.items if row["item_id"] == payload["item"]), None)
            if not item:
                raise ValueError("شمارهٔ سؤال نامعتبر است.")
            score = rating(payload["score"])
            rows = [dict(item_id=item["item_id"], respondent_id=session["user"],
                         concept_a=item["concept_a"], concept_b=item["concept_b"], scale_type=item["scale_type"],
                         raw_score=score, normalized_score=score / 10, demographic_bucket="",
                         source_name="ROBO local preview", retrieval_date=date.today().isoformat())]
            key = f"{session_id}:{item['item_id']}"
        self.store(kind, key, rows)
        return {"saved": True}

    def recommend(self, payload):
        user = identifier(payload["user"])
        temp_c, hours = float(payload["temp"]), float(payload["hours"])
        if not math.isfinite(temp_c) or not -40 <= temp_c <= 55 or not 0 <= hours <= 24:
            raise ValueError("دمای محیط یا مدت استفاده خارج از بازهٔ پیش‌نمایش است.")
        answers, avoid = payload["answers"], payload["avoid"]
        result, details = self.model.recommend(answers, avoid, temp_c=temp_c, hours=hours)
        context = {"temp_c": temp_c, "hours": hours, "temperature_source": "manual",
                   "body_type_B": self.model.scales["Q4_btype", answers.get("Q4_btype", "neutral")]}
        chain = self.model.engine["chain"]
        need = result.step_trace["step1_2_u_normalized"]
        matrix = chain.A * np.asarray([details["mask"].get(feature, 1) for feature in self.model.features])
        norms = np.linalg.norm(matrix, axis=1) * np.linalg.norm(need)
        baseline = np.divide(matrix @ need, norms, out=np.zeros(len(matrix)), where=norms != 0)
        ablated = copy(self.model)
        ablated.sensory = np.zeros_like(self.model.sensory)
        ablated_result, _ = ablated.recommend(answers, avoid, temp_c=temp_c, hours=hours)
        popularity = np.where(np.any(matrix, axis=1), self.popularity, -1)
        scores = {"profile": result.S, "content": baseline,
                  "sensory_ablated": ablated_result.S, "popularity": popularity}
        cosine = result.step_trace["step11_cosine_similarities"]
        mechanistic = result.step_trace.get("step8_E")

        def top(scores_for_arm):
            rows = []
            for index in np.argsort(-scores_for_arm, kind="stable")[:5]:
                rows.append({
                    "perfume": chain.perfume_names[index], "perfume_id": self.perfume_ids[index],
                    "score": float(scores_for_arm[index]),
                    "subsystem_scores": {
                        "profile_synthesis": float(result.S[index]),
                        "profile_cosine": float(cosine[index]),
                        "static_content_cosine": float(baseline[index]),
                        "sensory_ablated_synthesis": float(ablated_result.S[index]),
                        "community_popularity": self.popularity[index],
                        "mechanistic_E": None if mechanistic is None else float(mechanistic[index]),
                    },
                })
            return rows

        arm = "profile" if hashlib.sha256(f"{VERSION}:{user}".encode()).digest()[0] % 2 else "content"
        request_id = str(uuid4())
        # Only the assigned experimental arm is shown. Other baselines are logged.
        arms = {key: top(value) for key, value in scores.items()}
        shown = [{**row, "id": str(uuid4()), "rank": rank}
                 for rank, row in enumerate(arms[arm], 1)]
        self.store("recommendation", request_id,
                   dict(user=user, at=timestamp(), version=VERSION, arm=arm, shown=shown,
                        shadow={key: rows for key, rows in arms.items() if key != arm},
                        context=context, preference_vector=need.tolist()))
        return {"id": request_id, "arm": arm, "shown": shown,
                "unsupportedAvoidances": details["unsupportedAvoidances"]}

    def feedback(self, payload):
        rec_id = identifier(payload["recommendation"])
        user = identifier(payload["user"])
        outcome = payload["outcome"]
        if outcome not in {"after_smell", "after_wear"}:
            raise ValueError("مرحلهٔ ارزیابی نامعتبر است.")
        rec = self.fetch("recommendation", rec_id)
        if not rec or rec["user"] != user:
            raise ValueError("پیشنهاد یافت نشد.")
        impression = next((row for row in rec["shown"] if row["id"] == payload["impression"]), None)
        if not impression:
            raise ValueError("این عطر جزو پیشنهادهای نمایش‌داده‌شده نبود.")
        key = f"{impression['id']}:{outcome}"
        self.store("feedback", key, dict(recommendation=rec_id, user=user, impression=impression,
                                        arm=rec["arm"], version=rec["version"], context=rec["context"],
                                        score=rating(payload["score"]), outcome=outcome, at=timestamp()))
        return {"saved": True}

    def export(self, kind):
        with closing(sqlite3.connect(self.database)) as db:
            payloads = [json.loads(row[0]) for row in db.execute(
                "SELECT payload FROM events WHERE kind=? ORDER BY rowid", (kind,))]
        if kind not in SCHEMAS:
            return ("\n".join(json.dumps(row, ensure_ascii=False) for row in payloads)
                    + ("\n" if payloads else "")).encode(), "application/x-ndjson"
        with (DATA / SCHEMAS[kind]).open(encoding="utf-8-sig", newline="") as template:
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=next(csv.reader(template)))
            writer.writeheader()
            for rows in payloads:
                writer.writerows(rows)
        return output.getvalue().encode("utf-8-sig"), "text/csv; charset=utf-8"


class Handler(BaseHTTPRequestHandler):
    def send_body(self, content, kind, status=200):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)

    def send_json(self, payload, status=200):
        self.send_body(json.dumps(payload, ensure_ascii=False, allow_nan=False).encode(),
                       "application/json; charset=utf-8", status)

    def do_GET(self):
        if self.path in ("/", "/study.js", "/study.css"):
            files = {"/": ("index.html", "text/html"), "/study.js": ("study.js", "text/javascript"),
                     "/study.css": ("study.css", "text/css")}
            name, kind = files[self.path]
            return self.send_body((HERE / name).read_bytes(), f"{kind}; charset=utf-8")
        study = self.server.study
        if self.path == "/instrument":
            return self.send_json(dict(questions=study.questions, avoidances=study.avoidances,
                                       accords=study.accords))
        kind = self.path.removeprefix("/export/")
        if kind != self.path and kind in {"c2", "c3", "recommendation", "feedback"}:
            return self.send_body(*study.export(kind))
        self.send_error(404)

    def do_POST(self):
        if self.headers.get_content_type() != "application/json":
            return self.send_json({"error": "Expected JSON"}, 415)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 32768:
                raise ValueError("Invalid request length")
            payload = json.loads(self.rfile.read(length))
            study = self.server.study
            if self.path == "/session":
                result = study.session(payload["user"])
            elif self.path in ("/c2", "/c3"):
                result = study.instruments(payload, self.path[1:])
            elif self.path == "/recommend":
                result = study.recommend(payload)
            elif self.path == "/feedback":
                result = study.feedback(payload)
            else:
                return self.send_error(404)
            self.send_json(result)
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            self.send_json({"error": str(error)}, 400)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=5511)
    parser.add_argument("--database", type=Path, default=HERE / "pilot.sqlite3")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.study = Study(args.database)
        print(f"Study preview at http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
