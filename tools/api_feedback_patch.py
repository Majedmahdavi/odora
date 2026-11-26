# -*- coding: utf-8 -*-
"""
Server side of ROBO DS-F2 — NOT DEPLOYED. Reference patch for /opt/odora-api/api.py.
=====================================================================================

The browser half (src/js/data/feedback.js) is live and already queuing ratings
locally. It POSTs them to /api/feedback, which does not exist yet, so the queue
simply keeps filling and nothing breaks. This file is what makes the queue
drain. It is deliberately left undeployed — touching the production API is the
owner's call, not something to slip in.

WHY THE QUEUE MATTERS
    ROBO's `chain.calibrate()` is written and tested and has never run, because
    its satisfaction table has zero rows. Behind it sit the coupling
    coefficients α/β, the temperature slopes k, the subsystem weights w₁–w₃,
    and the unvalidated cold-start claim. ≥100 events is the threshold.

ONE DESIGN CONSTRAINT WORTH HONOURING
    ROBO's DQ-1 proves the synergy parameter s is unidentifiable from
    cold-only data, and that with a constant body factor only the product
    s(B−1) can be recovered. So `temp_c` must be stored per event, and the
    collection has to span at least two temperature branches before anyone
    tries to fit it. The client already sends temp_c; this schema keeps it.

TO DEPLOY
    1. append the schema below to the table setup in api.py
    2. append handle_feedback() and route POST /api/feedback to it
    3. systemctl restart odora-api
    4. check: curl -XPOST .../api/feedback -H 'Authorization: Bearer <tok>' \
              -d '{"events":[]}'  ->  {"stored":0}
"""

SCHEMA = """
CREATE TABLE IF NOT EXISTS feedback (
    id          TEXT PRIMARY KEY,       -- client-generated, makes POST idempotent
    user_id     INTEGER NOT NULL,
    at          TEXT    NOT NULL,
    perfume_id  TEXT    NOT NULL,
    verdict     TEXT    NOT NULL CHECK (verdict IN ('up','down')),
    rank        INTEGER,
    score       REAL,
    matcher_id  TEXT,
    temp_c      REAL,                   -- NULL = ranked from season, not live weather
    season      TEXT,
    strength    TEXT,
    gender      TEXT,
    src         TEXT,
    payload     TEXT,                   -- full row as JSON, so nothing is lost
    FOREIGN KEY (user_id) REFERENCES users(id)
);
CREATE INDEX IF NOT EXISTS idx_feedback_user ON feedback(user_id);
CREATE INDEX IF NOT EXISTS idx_feedback_perfume ON feedback(perfume_id);
"""

HANDLER = '''
def handle_feedback(self, user_id, body):
    """POST /api/feedback  {"events":[ ... ]}  ->  {"stored": n}

    Idempotent: the client keeps its queue until the server confirms, and may
    resend. INSERT OR IGNORE on the client-generated id makes a replay free.
    """
    events = body.get("events") or []
    if not isinstance(events, list) or len(events) > 500:
        return self._json(400, {"error": "bad-events"})

    rows = []
    for e in events:
        if not isinstance(e, dict):
            continue
        if e.get("verdict") not in ("up", "down"):
            continue
        if not e.get("id") or not e.get("perfume_id") and not e.get("perfumeId"):
            continue
        rows.append((
            str(e["id"])[:64],
            user_id,
            str(e.get("at") or "")[:40],
            str(e.get("perfumeId") or e.get("perfume_id"))[:80],
            e["verdict"],
            e.get("rank"),
            e.get("score"),
            (e.get("matcherId") or None),
            e.get("tempC"),
            e.get("season"),
            e.get("strength"),
            e.get("gender"),
            e.get("src"),
            json.dumps(e, ensure_ascii=False)[:4000],
        ))

    if rows:
        con = db()
        con.executemany(
            "INSERT OR IGNORE INTO feedback (id,user_id,at,perfume_id,verdict,"
            "rank,score,matcher_id,temp_c,season,strength,gender,src,payload) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
        con.commit()
    return self._json(200, {"stored": len(rows)})
'''

# A reading endpoint is intentionally not included. Calibration reads the
# sqlite file directly on the box; exposing the raw satisfaction table over
# HTTP buys nothing and widens the surface.

if __name__ == "__main__":
    print(__doc__)
    print(SCHEMA)
    print(HANDLER)
