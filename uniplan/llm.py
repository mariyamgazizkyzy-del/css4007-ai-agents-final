"""Provider-agnostic LLM client (OpenAI-compatible /chat/completions). Standard library only."""
import json
import os
import socket
import time
import urllib.error
import urllib.request


class LLMError(Exception):
    def __init__(self, message, kind="unknown", status=None):
        super().__init__(message)
        self.kind = kind  # config | auth | rate_limit | server | timeout | network | bad_response
        self.status = status


class Response:
    """Minimal HTTP response: .ok, .status, .json()."""

    def __init__(self, status, data=None, raw=b""):
        self.status = status
        self.ok = 200 <= status < 300
        self._data = data
        self._raw = raw

    def json(self):
        if self._data is not None:
            return self._data
        return json.loads(self._raw.decode("utf-8"))  # raises ValueError if not JSON


def load_config(env=None):
    env = os.environ if env is None else env
    api_key = (env.get("LLM_API_KEY") or "").strip()
    model = (env.get("LLM_MODEL") or "").strip()
    if not api_key or not model:
        raise LLMError("LLM_API_KEY and LLM_MODEL must be set in .env", kind="config")
    base_url = (env.get("LLM_BASE_URL") or "").strip() or "https://api.openai.com/v1"
    return {"api_key": api_key, "model": model, "base_url": base_url.rstrip("/")}


def load_env_file(path=".env"):
    """Load KEY=VALUE lines from .env into os.environ (optional file)."""
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    except OSError:
        pass


def default_fetch(url, headers, body, timeout_s):
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return Response(resp.status, raw=resp.read())
    except urllib.error.HTTPError as e:
        return Response(e.code, raw=b"")
    except urllib.error.URLError as e:
        if isinstance(e.reason, (TimeoutError, socket.timeout)):
            raise TimeoutError() from e
        raise


RETRYABLE = {"rate_limit", "server", "timeout", "network"}


def _once(messages, config, tools, fetch_impl, timeout_s):
    body = {"model": config["model"], "messages": messages}
    if tools:
        body["tools"] = tools
    headers = {"Content-Type": "application/json",
               "Authorization": f"Bearer {config['api_key']}"}
    try:
        res = fetch_impl(f"{config['base_url']}/chat/completions", headers, body, timeout_s)
    except TimeoutError:
        raise LLMError("Request failed: timeout", kind="timeout")
    except Exception:
        raise LLMError("Request failed: network", kind="network")
    if not res.ok:
        if res.status in (401, 403):
            kind = "auth"
        elif res.status == 429:
            kind = "rate_limit"
        elif res.status >= 500:
            kind = "server"
        else:
            kind = "bad_response"
        raise LLMError(f"HTTP {res.status}", kind=kind, status=res.status)
    try:
        data = res.json()
    except ValueError:
        raise LLMError("Response is not JSON", kind="bad_response")
    try:
        msg = data["choices"][0]["message"]
    except (KeyError, IndexError, TypeError):
        msg = None
    if not isinstance(msg, dict):
        raise LLMError("Response has no message", kind="bad_response")
    return {"content": msg.get("content") or "", "tool_calls": msg.get("tool_calls") or [],
            "message": msg}


def chat(messages, config=None, tools=None, fetch_impl=default_fetch,
         timeout_s=30, max_retries=2, backoff_s=0.5):
    """Send chat messages; retries transient errors. Never logs the API key."""
    if not isinstance(messages, list) or not messages:
        raise LLMError("messages must be a non-empty list", kind="config")
    config = config or load_config()
    attempt = 0
    while True:
        try:
            return _once(messages, config, tools, fetch_impl, timeout_s)
        except LLMError as e:
            if e.kind not in RETRYABLE or attempt >= max_retries:
                raise
            time.sleep(backoff_s * 2 ** attempt)
            attempt += 1
