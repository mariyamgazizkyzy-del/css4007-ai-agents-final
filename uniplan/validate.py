import json
import re
from datetime import date

INTENTS = ["course_info", "deadlines", "exam_countdown", "general"]
COURSE_INTENTS = {"course_info", "deadlines", "exam_countdown"}
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def validate_user_input(text):
    if not isinstance(text, str):
        return {"ok": False, "reason": "Input must be text."}
    value = text.strip()
    if not value:
        return {"ok": False, "reason": "Please enter a question."}
    if len(value) > 2000:
        return {"ok": False, "reason": "Question is too long (max 2000 characters)."}
    if _CONTROL.search(value):
        return {"ok": False, "reason": "Input contains invalid characters."}
    return {"ok": True, "value": value}


def validate_course_id(cid):
    if not isinstance(cid, str):
        return {"ok": False, "reason": "course_id must be a string."}
    value = cid.strip().upper()
    if not re.fullmatch(r"[A-Z]{2,4}[0-9]{3}", value):
        return {"ok": False, "reason": f"Invalid course id format: {cid}"}
    return {"ok": True, "value": value}


def validate_iso_date(s):
    if not isinstance(s, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s):
        return {"ok": False, "reason": "Date must be YYYY-MM-DD."}
    try:
        date.fromisoformat(s)
    except ValueError:
        return {"ok": False, "reason": f"Not a real calendar date: {s}"}
    return {"ok": True, "value": s}


def parse_json_strict(text):
    """Parse model output that should be a JSON object (tolerates ```json fences)."""
    if not isinstance(text, str):
        return {"ok": False, "reason": "Model output is not text."}
    cleaned = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.I)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        value = json.loads(cleaned)
    except ValueError:
        return {"ok": False, "reason": "Model output is not valid JSON."}
    if not isinstance(value, dict):
        return {"ok": False, "reason": "Model output must be a JSON object."}
    return {"ok": True, "value": value}


def validate_intent(obj):
    """Validate the structured intent object produced by the LLM."""
    allowed = {"intent", "course_id", "answer"}
    for k in obj:
        if k not in allowed:
            return {"ok": False, "reason": f"Unexpected field: {k}"}
    if obj.get("intent") not in INTENTS:
        return {"ok": False, "reason": f"intent must be one of: {', '.join(INTENTS)}"}
    if obj["intent"] in COURSE_INTENTS:
        c = validate_course_id(obj.get("course_id"))
        if not c["ok"]:
            return c
        return {"ok": True, "value": {"intent": obj["intent"], "course_id": c["value"]}}
    answer = obj.get("answer")
    if not isinstance(answer, str) or not answer.strip():
        return {"ok": False, "reason": "general intent requires a non-empty 'answer' string"}
    return {"ok": True, "value": {"intent": "general", "answer": answer.strip()}}
