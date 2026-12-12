"""Smoke test the local study lifecycle using a temporary synthetic database."""

from contextlib import closing
import importlib.util
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from uuid import uuid4

import numpy as np


path = Path(__file__).with_name("study") / "server.py"
spec = importlib.util.spec_from_file_location("local_study", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
with TemporaryDirectory() as directory:
    db = Path(directory) / "synthetic.sqlite3"
    study = module.Study(db)
    user = str(uuid4())
    session = study.session(user)
    assert len(session["stimuli"]) == 20 and len(session["items"]) == 21
    for index in range(20):
        study.instruments({"session":session["id"], "index":index, "rt":1000,
                           "accord":"floral", "score":5}, "c2")
    for item in session["items"]:
        study.instruments({"session":session["id"], "item":item["item_id"], "score":5}, "c3")
    payload = dict(user=user, temp=22, hours=2, avoid=[],
                   answers={"Q1_audio":"bass","Q2_color":"orange_red","Q3_mood":"calm"})
    recommendation = study.recommend(payload)
    assert len(recommendation["shown"]) == 5
    valid_ids = {row["id"] for row in study.model.catalog_rows}
    assert all(row["perfume_id"] in valid_ids for row in recommendation["shown"])
    assert len(study.model.engine["chain"].A) == len(valid_ids)
    event = dict(user=user, recommendation=recommendation["id"],
                 impression=recommendation["shown"][0]["id"], outcome="after_wear", score=7)
    study.feedback(event)
    study.feedback(event)
    assert len(study.export("feedback")[0].splitlines()) == 1
    assert len(study.export("c2")[0].decode("utf-8-sig").splitlines()) == 41
    assert len(study.export("c3")[0].decode("utf-8-sig").splitlines()) == 22
    stored = json.loads(study.export("recommendation")[0].splitlines()[0])
    assert set(stored["shadow"]) | {stored["arm"]} == {
        "profile", "content", "sensory_ablated", "popularity"}
    for shadow in stored["shadow"].values():
        assert all(row["perfume_id"] in valid_ids for row in shadow)
    assert stored["context"]["body_type_B"] == 1
    print(f"PASS: 20 stimuli, 21 questions, 4 models, {len(valid_ids)} current Odora IDs, deduplicated feedback")
