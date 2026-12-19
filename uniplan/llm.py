"""LLM client: OpenAI-compatible chat API, timeout, retries, typed errors (stdlib only)."""
import json
import os
import time
import urllib.error
import urllib.request


class LLMError(Exception):
    def __init__(self, kind, message):
        super().__init__(message)
        self.kind = kind  # config | rate_limit | server | timeout | network | bad_response


def load_env(path=".env"):
    """Tiny .env loader so no extra dependency is needed."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


class LLMClient:
    def __init__(self, api_key=None, model=None, base_url=None, timeout=30, retries=2):
        load_env()
        self.api_key = api_key or os.environ.get("LLM_API_KEY")
        self.model = model or os.environ.get("LLM_MODEL")
        self.base_url = (base_url or os.environ.get("LLM_BASE_URL")
                         or "https://api.openai.com/v1").rstrip("/")
        self.timeout = timeout
        self.retries = retries
        if not self.api_key or not self.model:
            raise LLMError("config", "LLM_API_KEY and LLM_MODEL must be set in .env")

    def chat(self, messages, tools=None):
        """Return the assistant message dict (may contain tool_calls)."""
        body = {"model": self.model, "messages": messages, "temperature": 0}
        if tools:
            body["tools"] = tools
        data = json.dumps(body).encode("utf-8")
        last = None
        for attempt in range(self.retries + 1):
            req = urllib.request.Request(
                f"{self.base_url}/chat/completions", data=data, method="POST",
                headers={"Content-Type": "application/json",
                         "Authorization": f"Bearer {self.api_key}"})
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
                return payload["choices"][0]["message"]
            except urllib.error.HTTPError as e:
                kind = "rate_limit" if e.code == 429 else "server" if e.code >= 500 else "bad_response"
                last = LLMError(kind, f"HTTP {e.code}")
                if kind == "bad_response":
                    raise last
            except TimeoutError:
                last = LLMError("timeout", "request timed out")
            except urllib.error.URLError as e:
                last = LLMError("timeout" if "timed out" in str(e.reason) else "network", str(e.reason))
            except (KeyError, IndexError, json.JSONDecodeError):
                raise LLMError("bad_response", "unexpected response format")
            if attempt < self.retries:
                time.sleep(2 ** attempt)
        raise last
