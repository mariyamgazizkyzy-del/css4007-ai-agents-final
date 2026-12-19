import json
import os
import re

DEFAULT_PATH = os.path.join(os.path.dirname(__file__), "..", "logs", "run.jsonl")


def redact(value):
    if isinstance(value, str):
        value = re.sub(r"sk-[A-Za-z0-9_-]{8,}", "[REDACTED]", value)
        value = re.sub(r"Bearer\s+\S+", "Bearer [REDACTED]", value, flags=re.I)
        return value[:500]
    if isinstance(value, list):
        return [redact(v) for v in value]
    if isinstance(value, dict):
        return {k: redact(v) for k, v in value.items()}
    return value


def append_log(entry, path=DEFAULT_PATH):
    """Append one JSON line to the execution log. Secrets are redacted."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(redact(entry), ensure_ascii=False) + "\n")
