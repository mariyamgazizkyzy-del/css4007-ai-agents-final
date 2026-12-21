import json
import os
import re
import tempfile
import unittest
from datetime import date
from unittest import mock

import main
from uniplan.data import days_until, load_courses
from uniplan.logger import append_log, redact


class Week17FinalTests(unittest.TestCase):
    def test_redact_masks_api_keys_and_bearer_tokens(self):
        out = redact({"k": "key sk-abcdef1234567890 end", "h": "Authorization: Bearer abc.def.ghi"})
        self.assertNotIn("sk-abcdef1234567890", out["k"])
        self.assertNotIn("abc.def.ghi", out["h"])
        self.assertIn("[REDACTED]", out["k"])
        self.assertIn("[REDACTED]", out["h"])

    def test_redact_reaches_nested_values_and_truncates_long_text(self):
        out = redact({"a": [{"b": "sk-abcdef1234567890"}], "long": "x" * 1000})
        self.assertEqual(out["a"][0]["b"], "[REDACTED]")
        self.assertEqual(len(out["long"]), 500)

    def test_append_log_writes_one_valid_json_line_per_run(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "nested", "run.jsonl")
            append_log({"goal": "first", "token": "sk-abcdef1234567890"}, path=path)
            append_log({"goal": "second"}, path=path)
            with open(path, encoding="utf-8") as f:
                lines = [json.loads(line) for line in f]
        self.assertEqual([e["goal"] for e in lines], ["first", "second"])
        self.assertEqual(lines[0]["token"], "[REDACTED]")

    def test_dataset_is_consistent(self):
        courses = load_courses()
        self.assertGreaterEqual(len(courses), 3)
        for cid, c in courses.items():
            self.assertRegex(cid, r"^[A-Z]{2,3}\d{3}$")
            self.assertTrue(c["title"].strip())
            self.assertGreater(c["credits"], 0)
            date.fromisoformat(c["exam_date"])
            self.assertTrue(c["deadlines"])
            for d in c["deadlines"]:
                self.assertTrue(d["name"].strip())
                self.assertRegex(d["date"], r"^\d{4}-\d{2}-\d{2}$")
                date.fromisoformat(d["date"])

    def test_days_until_handles_leap_day_and_year_boundary(self):
        self.assertEqual(days_until("2028-02-29", today=date(2028, 2, 28)), 1)
        self.assertEqual(days_until("2027-01-01", today=date(2026, 12, 31)), 1)
        self.assertEqual(days_until("2026-12-31", today=date(2026, 12, 31)), 0)

    def test_cli_returns_only_the_answer_and_uses_the_file_logger(self):
        fake = {"status": "ok", "answer": "Done.", "trace": []}
        with mock.patch.object(main, "run_agent", return_value=fake) as agent:
            self.assertEqual(main.ask("When is the AI101 exam?"), "Done.")
        self.assertIs(agent.call_args.kwargs["logger"], main.append_log)


if __name__ == "__main__":
    unittest.main()
