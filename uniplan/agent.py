"""Agent loop: user request -> LLM (tools registered) -> tool call? -> validate args -> execute -> log
-> tool result back to the LLM -> ... -> final answer grounded in tool results. Bounded by max_steps."""
import json
import re
from datetime import datetime, timezone

from . import llm
from .data import load_courses
from .llm import LLMError
from .prompts import TOOL_REMINDER, build_agent_messages
from .tools import run_tool, tool_schemas
from .validate import validate_user_input

COURSE_CODE = re.compile(r"\b[A-Za-z]{2,4}[0-9]{3}\b")
MAX_CALLS_PER_STEP = 4


def _compact(obj):
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False)


def ungrounded_values(answer, tool_calls, question, today):
    """Dates, credits and day counts in the answer must come from tool results, the question or today."""
    ok = [t for t in tool_calls if t["ok"]]
    if not ok:
        return []
    facts = _compact([t["result"] for t in ok]) + " " + question + " " + today.isoformat()
    bad = []
    for d in re.findall(r"\b[0-9]{4}-[0-9]{2}-[0-9]{2}\b", answer):
        if d not in facts:
            bad.append(d)
    for m in re.finditer(r"([0-9]+)\s*credits?\b", answer, re.I):
        if f'"credits":{m.group(1)}' not in facts:
            bad.append(f"{m.group(1)} credits")
    for m in re.finditer(r"([0-9]+)\s*days?\b", answer, re.I):
        n = m.group(1)
        if f'"days":{n}' not in facts and f'"days":-{n}' not in facts:
            bad.append(f"{n} days")
    return bad


def _parse_args(raw):
    if not isinstance(raw, str):
        return raw
    try:
        return json.loads(raw)
    except ValueError:
        return raw[:200]


def _run(question, chat_fn, courses, today, max_steps):
    trace = []
    inp = validate_user_input(question)
    if not inp["ok"]:
        return {"status": "invalid_input", "answer": inp["reason"], "trace": trace, "tool_calls": []}
    courses = courses if courses is not None else load_courses()
    ctx = {"courses": courses, "today": today}
    tools = tool_schemas()
    messages = build_agent_messages(inp["value"], today)
    tool_calls = []
    needs_data = bool(COURSE_CODE.search(inp["value"]))
    nudged = False
    regrounded = False

    for step in range(1, max_steps + 1):
        try:
            reply = chat_fn(messages, tools=tools)
        except LLMError as e:
            trace.append({"step": "llm", "n": step, "error": e.kind})
            return {"status": "llm_error",
                    "answer": f"The language model is unavailable ({e.kind}). Try again later.",
                    "trace": trace, "tool_calls": tool_calls}

        calls = reply.get("tool_calls") or []
        if not calls:
            content = reply.get("content")
            text = content.strip() if isinstance(content, str) else ""
            trace.append({"step": "llm", "n": step, "tool_calls": 0})
            # Guard: a question about a course must be answered from tool results, not model memory.
            if needs_data and not tool_calls:
                if not nudged:
                    nudged = True
                    messages.append({"role": "assistant", "content": text})
                    messages.append({"role": "user", "content": TOOL_REMINDER})
                    trace.append({"step": "guard", "reason": "course question answered without tools"})
                    continue
                return {"status": "ungrounded",
                        "answer": "I could not verify this with the course data, so I will not answer it.",
                        "trace": trace, "tool_calls": tool_calls}
            if not text:
                return {"status": "invalid_output",
                        "answer": "The model returned an empty answer. Please try again.",
                        "trace": trace, "tool_calls": tool_calls}
            bad = ungrounded_values(text, tool_calls, inp["value"], today)
            if any(t["ok"] for t in tool_calls):
                trace.append({"step": "grounding", "ok": len(bad) == 0, "bad": bad})
            if bad:
                if not regrounded:
                    regrounded = True
                    messages.append({"role": "assistant", "content": text})
                    messages.append({"role": "user", "content":
                                     f"Your answer contains values that are not in the tool results: "
                                     f"{', '.join(bad)}. Rewrite it using only the tool results."})
                    continue
                return {"status": "ungrounded",
                        "answer": "I could not produce an answer that matches the course data.",
                        "trace": trace, "tool_calls": tool_calls}
            return {"status": "ok", "answer": text, "trace": trace, "tool_calls": tool_calls}

        trace.append({"step": "llm", "n": step, "tool_calls": len(calls)})
        messages.append(reply.get("message") or {"role": "assistant",
                                                 "content": reply.get("content") or "",
                                                 "tool_calls": calls})
        for i, call in enumerate(calls):
            cid = call.get("id") or f"call_{step}_{i}"
            fn = call.get("function") or {}
            name = fn.get("name")
            if i >= MAX_CALLS_PER_STEP:
                outcome = {"ok": False, "kind": "too_many_calls",
                           "error": f"At most {MAX_CALLS_PER_STEP} tool calls per step"}
            else:
                outcome = run_tool(name, fn.get("arguments"), ctx)
            args = outcome.get("args")
            record = {"tool": name, "args": args if args is not None else _parse_args(fn.get("arguments")),
                      "ok": outcome["ok"]}
            if outcome["ok"]:
                record["result"] = outcome["result"]
            else:
                record["kind"] = outcome["kind"]
                record["error"] = outcome["error"]
            tool_calls.append(record)
            trace.append({"step": "tool_call", **record})
            messages.append({"role": "tool", "tool_call_id": cid,
                             "content": json.dumps(outcome["result"] if outcome["ok"]
                                                   else {"error": outcome["error"]}, ensure_ascii=False)})

    trace.append({"step": "stop", "reason": "step_limit"})
    return {"status": "step_limit",
            "answer": "I could not finish within the step limit. Please simplify the question.",
            "trace": trace, "tool_calls": tool_calls}


def run_agent(question, chat_fn=None, courses=None, today=None, max_steps=5, logger=None):
    """Public entry point. Pass `logger` (e.g. append_log) to record the tool execution log."""
    chat_fn = chat_fn or llm.chat
    today = today or datetime.now(timezone.utc).date()
    result = _run(question, chat_fn, courses, today, max_steps)
    if logger:
        try:
            logger({"ts": datetime.now(timezone.utc).isoformat(),
                    "goal": question if isinstance(question, str) else str(question),
                    "status": result["status"], "tool_calls": result["tool_calls"],
                    "trace": result["trace"]})
        except Exception:
            pass  # logging must never break the agent
    return result
