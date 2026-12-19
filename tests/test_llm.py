import unittest

from uniplan.llm import LLMError, Response, chat, load_config

CONFIG = {"api_key": "k", "model": "m", "base_url": "http://x/v1"}
MSG = [{"role": "user", "content": "hi"}]


def ok(content):
    return Response(200, {"choices": [{"message": {"content": content}}]})


def fail(status):
    return Response(status, {})


class LLMTests(unittest.TestCase):
    def test_returns_assistant_text(self):
        r = chat(MSG, config=CONFIG, fetch_impl=lambda *a: ok("hello"))
        self.assertEqual(r["content"], "hello")

    def test_missing_config_is_rejected(self):
        with self.assertRaises(LLMError) as cm:
            load_config({})
        self.assertEqual(cm.exception.kind, "config")

    def test_retries_429_then_succeeds(self):
        n = {"v": 0}

        def f(*a):
            n["v"] += 1
            return fail(429) if n["v"] < 3 else ok("done")
        r = chat(MSG, config=CONFIG, backoff_s=0.001, fetch_impl=f)
        self.assertEqual(r["content"], "done")
        self.assertEqual(n["v"], 3)

    def test_auth_error_is_not_retried(self):
        n = {"v": 0}

        def f(*a):
            n["v"] += 1
            return fail(401)
        with self.assertRaises(LLMError) as cm:
            chat(MSG, config=CONFIG, backoff_s=0.001, fetch_impl=f)
        self.assertEqual(cm.exception.kind, "auth")
        self.assertEqual(n["v"], 1)

    def test_malformed_response_is_rejected(self):
        with self.assertRaises(LLMError) as cm:
            chat(MSG, config=CONFIG, fetch_impl=lambda *a: Response(200, {}))
        self.assertEqual(cm.exception.kind, "bad_response")

    def test_timeout_is_retried_then_reported(self):
        def f(*a):
            raise TimeoutError()
        with self.assertRaises(LLMError) as cm:
            chat(MSG, config=CONFIG, backoff_s=0.001, max_retries=1, fetch_impl=f)
        self.assertEqual(cm.exception.kind, "timeout")


if __name__ == "__main__":
    unittest.main()
