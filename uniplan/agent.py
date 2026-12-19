"""Agent loop: LLM picks tools -> validate -> execute -> result to LLM -> grounded answer."""
import json
import os
import re
from datetime import date, datetime, timezone

from .data import load_courses
from .llm import LLMError
from .prompts import REMINDER, SYSTEM_PROMPT
from .tools import TOOL_SCHEMAS, ToolError, execute_tool
from .validate import validate_goal

MAX_STEPS = 5
MAX_TOOLS_PER_STEP = 4
COURSE_MENTION = re.compile(r"\b[A-Za-z]{2,4}\s?\d{3}\b")
_SECRET = re.compile(r"(sk-[A-Za-z0-9_\-]{8,}|Bearer\s+\S+)")


def redact(text):
    key = os.environ.get("LLM_API_KEY")
    if key:
        text = text.replace(key, "[REDACTED]")
    return _SECRET.sub("[REDACTED]", text)


def _log(record, path):
    if not path:
        return
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    line = redact(json.dumps(record, ensure_ascii=False))
    with open(path, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def run_agent(goal, llm, *, today=None, courses=None, max_steps=MAX_STEPS,
              max_tools_per_step=MAX_TOOLS_PER_STEP, log_path="logs/run.jsonl"):
    record = {"time": datetime.now(timezone.utc).isoformat(), "goal": goal,
              "tool_calls": [], "steps": 0, "status": None}

    def finish(status, answer):
        record["status"] = status
        record["answer"] = answer
        _log(record, log_path)
        return {"status": status, "answer": answer, "tool_calls": record["tool_calls"]}

    try:
        goal = validate_goal(goal)
    except ValueError as e:
        return finish("invalid_input", str(e))

    ctx = {"courses": courses or load_courses(), "today": today or date.today()}
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": goal}]
    needs_tool = bool(COURSE_MENTION.search(goal))
    reminded = False

    for step in range(1, max_steps + 1):
        record["steps"] = step
        try:
            msg = llm.chat(messages, TOOL_SCHEMAS)
        except LLMError as e:
            return finish(f"llm_error:{e.kind}", f"The language model is unavailable ({e.kind}).")

        calls = msg.get("tool_calls") or []
        if calls:
            messages.append({"role": "assistant", "content": msg.get("content"),
                             "tool_calls": calls})
            for i, call in enumerate(calls):
                if i >= max_tools_per_step:
                    result = {"error": "too many tool calls in one step"}
                    outcome = "skipped_limit"
                    name, args = call["function"]["name"], None
                else:
                    name = call["function"]["name"]
                    try:
                        args = json.loads(call["function"].get("arguments") or "{}")
                        result = {"ok": True, "data": execute_tool(name, args, ctx)}
                        outcome = "ok"
                    except json.JSONDecodeError:
                        args, result, outcome = None, {"error": "arguments are not valid JSON"}, "invalid_json"
                    except ToolError as e:
                        result, outcome = {"error": str(e)}, "error"
                record["tool_calls"].append({"name": name, "args": args, "outcome": outcome,
                                             "result": result})
                messages.append({"role": "tool", "tool_call_id": call.get("id", f"call_{i}"),
                                 "content": json.dumps(result, ensure_ascii=False)})
            continue

        text = (msg.get("content") or "").strip()
        if not text:
            return finish("invalid_output", "The model returned an empty answer.")
        if needs_tool and not record["tool_calls"]:
            if reminded:
                return finish("ungrounded", "I cannot answer this without checking the course data.")
            reminded = True
            messages.append({"role": "assistant", "content": text})
            messages.append({"role": "system", "content": REMINDER})
            continue
        return finish("ok", text)

    return finish("step_limit", "Stopped: step limit reached before a final answer.")
