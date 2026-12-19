import copy
import json


def call(name, args, id="c1"):
    a = args if isinstance(args, str) else json.dumps(args)
    return {"id": id, "type": "function", "function": {"name": name, "arguments": a}}


def tool_reply(*calls):
    return {"content": "", "tool_calls": list(calls)}


def text(content):
    return {"content": content, "tool_calls": []}


def script(*replies):
    """Scripted mock LLM: each element is one reply (or an Exception to raise); the last repeats."""
    state = {"i": 0}
    seen = []

    def fn(messages, tools=None):
        seen.append({"messages": copy.deepcopy(messages), "tools": tools})
        r = replies[min(state["i"], len(replies) - 1)]
        state["i"] += 1
        if isinstance(r, Exception):
            raise r
        return r

    fn.seen = seen
    return fn


def tool_messages(msgs):
    return [json.loads(m["content"]) for m in msgs if m["role"] == "tool"]
