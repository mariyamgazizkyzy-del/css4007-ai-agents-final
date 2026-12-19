"""Tool schemas, strict argument validation, safe dispatch. All tools are read-only."""
import re
from datetime import date

from .data import load_courses

CODE_RE = re.compile(r"^[A-Z]{2,4}[0-9]{3}$")


class ToolError(Exception):
    pass


def _fn(name, desc, props, required):
    return {"type": "function", "function": {
        "name": name, "description": desc,
        "parameters": {"type": "object", "properties": props,
                       "required": required, "additionalProperties": False}}}


_CODE = {"type": "string", "description": "Course code, e.g. AI101"}
TOOL_SCHEMAS = [
    _fn("get_course_info", "Get course name, instructor, credits and exam date.",
        {"course_code": _CODE}, ["course_code"]),
    _fn("get_course_deadlines", "Get the list of assignment deadlines of a course.",
        {"course_code": _CODE}, ["course_code"]),
    _fn("days_until", "Number of days from today until an ISO date (negative = past).",
        {"date": {"type": "string", "description": "YYYY-MM-DD"}}, ["date"]),
]


def _only(args, allowed):
    if not isinstance(args, dict):
        raise ToolError("arguments must be a JSON object")
    extra = set(args) - allowed
    missing = allowed - set(args)
    if extra:
        raise ToolError(f"unexpected arguments: {sorted(extra)}")
    if missing:
        raise ToolError(f"missing arguments: {sorted(missing)}")


def _course(args, courses):
    _only(args, {"course_code"})
    code = args["course_code"]
    if not isinstance(code, str) or not CODE_RE.match(code):
        raise ToolError("course_code must look like AI101")
    if code not in courses:
        raise ToolError(f"course {code} not found")
    return courses[code]


def get_course_info(args, ctx):
    c = _course(args, ctx["courses"])
    return {k: c[k] for k in ("code", "name", "instructor", "credits", "exam_date")}


def get_course_deadlines(args, ctx):
    c = _course(args, ctx["courses"])
    return {"code": c["code"], "deadlines": c["deadlines"]}


def days_until(args, ctx):
    _only(args, {"date"})
    try:
        target = date.fromisoformat(args["date"])
    except (TypeError, ValueError):
        raise ToolError("date must be a valid ISO date YYYY-MM-DD")
    return {"date": args["date"], "today": ctx["today"].isoformat(),
            "days": (target - ctx["today"]).days}


REGISTRY = {"get_course_info": get_course_info,
            "get_course_deadlines": get_course_deadlines,
            "days_until": days_until}


def execute_tool(name, args, ctx):
    """Permission check is in code: names outside REGISTRY can never run."""
    fn = REGISTRY.get(name)
    if fn is None:
        raise ToolError(f"tool '{name}' is not allowed")
    return fn(args, ctx)
