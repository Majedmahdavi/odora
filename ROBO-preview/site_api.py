"""Local Odora adapter for the validated reference profile entry point."""

import math
import threading

from profile_preview import ProfilePreview


_model = None
_lock = threading.Lock()


def recommend(payload):
    global _model
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object")
    answers, identifiers = payload.get("answers"), payload.get("ids")
    gender = payload.get("gender")
    temperature, hours = payload.get("tempC"), payload.get("hours", 2)
    avoid = payload.get("avoid", [])
    if gender not in {"feminine", "masculine", "unisex"}:
        raise ValueError("Invalid gender")
    if not isinstance(answers, dict) or any(not isinstance(v, str) for v in answers.values()):
        raise ValueError("Invalid profile answers")
    if not isinstance(identifiers, list) or len(identifiers) > 3000 or any(not isinstance(i,str) for i in identifiers):
        raise ValueError("Invalid catalog IDs")
    if not isinstance(avoid, list) or any(not isinstance(i,str) for i in avoid):
        raise ValueError("Invalid avoidance options")
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in (temperature,hours)):
        raise ValueError("Invalid numeric context")
    if not -40 <= temperature <= 55 or not 0 <= hours <= 24:
        raise ValueError("Context outside preview range")
    with _lock:
        if _model is None:
            _model = ProfilePreview()
        model = _model
    result, info = model.recommend(answers, avoid, temp_c=temperature, hours=hours)
    allowed = set(identifiers)
    similarities = result.step_trace["step11_cosine_similarities"]
    return {"version":"robo-current-catalog-v3", "catalog":model.catalog_report,
            "unsupportedAvoidances":info["unsupportedAvoidances"],
            "matches":[{"id":row["id"],"similarity":max(0,min(1,float(similarities[i]))),
                        "rawScore":float(result.S[i])}
                       for i,row in enumerate(model.catalog_rows)
                       if row["id"] in allowed and row["gender"] == gender]}
