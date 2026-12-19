"""Tools exposed to the LLM: JSON schema, strict validator (runs in code BEFORE execution),
execute function. Failures are returned as {"error"} so the model reports them, not invents data."""
from . import data
from .validate import validate_course_id, validate_iso_date


def _check_object(args, allowed):
    if not isinstance(args, dict):
        return {"ok": False, "reason": "arguments must be a JSON object"}
    for k in args:
        if k not in allowed:
            return {"ok": False, "reason": f"unexpected argument: {k}"}
    return {"ok": True}


_COURSE_ID_SCHEMA = {
    "type": "object",
    "properties": {"course_id": {"type": "string",
                                 "description": "Course code such as AI101, ML201 or DB210"}},
    "required": ["course_id"],
    "additionalProperties": False,
}


def _validate_course_args(args):
    o = _check_object(args, ["course_id"])
    if not o["ok"]:
        return o
    c = validate_course_id(args.get("course_id"))
    return {"ok": True, "value": {"course_id": c["value"]}} if c["ok"] else c


def _validate_date_args(args):
    o = _check_object(args, ["date"])
    if not o["ok"]:
        return o
    d = validate_iso_date(args.get("date"))
    return {"ok": True, "value": {"date": d["value"]}} if d["ok"] else d


TOOLS = {
    "get_course_info": {
        "description": "Look up a course in the university dataset: title, number of credits and exam date. Use for any question about a specific course.",
        "parameters": _COURSE_ID_SCHEMA,
        "validate": _validate_course_args,
        "execute": lambda a, ctx: data.get_course_info(a["course_id"], ctx["courses"]),
    },
    "get_course_deadlines": {
        "description": "List assignment/quiz deadlines of a course, sorted by date. Use for questions about what is due and when.",
        "parameters": _COURSE_ID_SCHEMA,
        "validate": _validate_course_args,
        "execute": lambda a, ctx: data.get_course_deadlines(a["course_id"], ctx["courses"]),
    },
    "days_until": {
        "description": "Number of whole days from today to a date (negative if the date is in the past). Always use this for date arithmetic instead of computing it yourself.",
        "parameters": {
            "type": "object",
            "properties": {"date": {"type": "string", "description": "Date in YYYY-MM-DD format"}},
            "required": ["date"],
            "additionalProperties": False,
        },
        "validate": _validate_date_args,
        "execute": lambda a, ctx: {"date": a["date"], "days": data.days_until(a["date"], ctx["today"])},
    },
}


def tool_schemas():
    """Tool definitions in the OpenAI-compatible `tools` format."""
    return [{"type": "function",
             "function": {"name": n, "description": t["description"], "parameters": t["parameters"]}}
            for n, t in TOOLS.items()]


def run_tool(name, raw_args, ctx):
    """Safely run one tool call requested by the model. Never raises.
    Order: known tool? -> JSON parses? -> arguments valid? -> execute (try/except)."""
    import json
    if not isinstance(name, str) or name not in TOOLS:
        return {"ok": False, "kind": "unknown_tool", "error": f"Unknown tool: {str(name)[:50]}"}
    args = raw_args
    if isinstance(raw_args, str):
        try:
            args = {} if raw_args.strip() == "" else json.loads(raw_args)
        except ValueError:
            return {"ok": False, "kind": "invalid_arguments", "error": "Arguments are not valid JSON"}
    tool = TOOLS[name]
    v = tool["validate"](args)
    if not v["ok"]:
        return {"ok": False, "kind": "invalid_arguments", "error": f"Invalid arguments: {v['reason']}"}
    try:
        result = tool["execute"](v["value"], ctx)
    except Exception as e:
        return {"ok": False, "kind": "tool_failed", "error": f"Tool failed: {str(e)[:100]}"}
    if isinstance(result, dict) and result.get("error"):
        return {"ok": False, "kind": "not_found", "error": result["error"]}
    return {"ok": True, "result": result, "args": v["value"]}
