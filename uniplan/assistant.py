"""Week 12 pipeline: input validation -> LLM (structured JSON) -> output validation
-> data lookup -> answer built from real data. (Kept for reference; the agent replaces the fixed lookup.)"""
import re
from datetime import datetime, timezone

from . import llm
from .data import days_until, get_course_deadlines, get_course_info, load_courses
from .llm import LLMError
from .prompts import build_intent_messages, build_repair_messages
from .validate import parse_json_strict, validate_intent, validate_iso_date, validate_user_input


def _run(question, chat_fn, courses, today, max_format_retries):
    trace = []
    inp = validate_user_input(question)
    if not inp["ok"]:
        return {"status": "invalid_input", "answer": inp["reason"], "trace": trace}
    courses = courses if courses is not None else load_courses()

    messages = build_intent_messages(inp["value"])
    intent = None
    for attempt in range(max_format_retries + 1):
        try:
            reply = chat_fn(messages)
        except LLMError as e:
            trace.append({"step": "llm", "error": e.kind})
            return {"status": "llm_error",
                    "answer": f"The language model is unavailable ({e.kind}). Try again later.",
                    "trace": trace}
        parsed = parse_json_strict(reply["content"])
        checked = validate_intent(parsed["value"]) if parsed["ok"] else parsed
        if (checked["ok"] and checked["value"]["intent"] == "general"
                and re.search(r"\b[A-Za-z]{2,4}[0-9]{3}\b", inp["value"])):
            checked = {"ok": False, "reason": "the question mentions a course code, so use course_info, deadlines or exam_countdown, not general"}
        trace.append({"step": "llm_output", "attempt": attempt, "valid": checked["ok"],
                      "reason": None if checked["ok"] else checked["reason"]})
        if checked["ok"]:
            intent = checked["value"]
            break
        messages = build_repair_messages(inp["value"], reply["content"], checked["reason"])
    if intent is None:
        return {"status": "invalid_output", "answer": "I could not understand the request. Please rephrase it.", "trace": trace}

    if intent["intent"] == "general":
        return {"status": "ok", "intent": intent, "answer": intent["answer"], "trace": trace}

    cid = intent["course_id"]
    no_data = {"status": "not_found", "intent": intent, "answer": f"I have no data for {cid}.", "trace": trace}

    if intent["intent"] == "course_info":
        r = get_course_info(cid, courses)
        trace.append({"step": "lookup", "intent": intent["intent"], "course_id": cid, "found": "error" not in r})
        if "error" in r:
            return no_data
        return {"status": "ok", "intent": intent, "trace": trace,
                "answer": f"{r['course_id']} — {r['title']}: {r['credits']} credits, exam on {r['exam_date']}."}

    if intent["intent"] == "deadlines":
        r = get_course_deadlines(cid, courses)
        trace.append({"step": "lookup", "intent": intent["intent"], "course_id": cid, "found": "error" not in r})
        if "error" in r:
            return no_data
        lines = "\n".join(f"- {d['name']}: {d['date']}" for d in r["deadlines"])
        return {"status": "ok", "intent": intent, "trace": trace,
                "answer": f"Deadlines for {r['course_id']}:\n{lines}"}

    info = get_course_info(cid, courses)  # exam_countdown
    trace.append({"step": "lookup", "intent": intent["intent"], "course_id": cid, "found": "error" not in info})
    if "error" in info:
        return no_data
    if not validate_iso_date(info["exam_date"])["ok"]:
        return {"status": "data_error", "intent": intent,
                "answer": f"Exam date for {cid} is invalid in the dataset.", "trace": trace}
    n = days_until(info["exam_date"], today)
    when = f"{n} day(s) left" if n > 0 else "the exam is today" if n == 0 else f"the exam was {-n} day(s) ago"
    return {"status": "ok", "intent": intent, "trace": trace,
            "answer": f"{info['course_id']} exam is on {info['exam_date']}: {when}."}


def handle(question, chat_fn=None, courses=None, today=None, max_format_retries=1, logger=None):
    """Public entry point. Pass `logger` to record an execution trace."""
    chat_fn = chat_fn or llm.chat
    today = today or datetime.now(timezone.utc).date()
    result = _run(question, chat_fn, courses, today, max_format_retries)
    if logger:
        try:
            logger({"ts": datetime.now(timezone.utc).isoformat(),
                    "goal": question if isinstance(question, str) else str(question),
                    "status": result["status"], "intent": result.get("intent"),
                    "trace": result["trace"]})
        except Exception:
            pass
    return result
