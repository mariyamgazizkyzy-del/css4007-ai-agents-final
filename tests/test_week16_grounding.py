import unittest
from datetime import date

from helpers import call, script, text, tool_reply
from uniplan.agent import run_agent
from uniplan.data import load_courses

courses = load_courses()
today = date(2026, 12, 14)


def run(q, f):
    return run_agent(q, chat_fn=f, courses=courses, today=today)


class Week16Tests(unittest.TestCase):
    def test_invented_exam_date_is_caught_and_rewritten(self):
        f = script(tool_reply(call("get_course_info", {"course_id": "AI101"})),
                   text("The AI101 exam is on 2026-05-05."), text("The AI101 exam is on 2026-12-18."))
        r = run("When is the AI101 exam?", f)
        self.assertEqual(r["status"], "ok")
        self.assertIn("2026-12-18", r["answer"])
        self.assertTrue(any(t["step"] == "grounding" and t["ok"] is False for t in r["trace"]))
        self.assertIn("2026-05-05", f.seen[2]["messages"][-1]["content"])

    def test_answer_still_ungrounded_after_rewrite_is_refused(self):
        f = script(tool_reply(call("get_course_info", {"course_id": "AI101"})),
                   text("Exam on 2026-05-05."), text("Exam on 2026-06-06."))
        self.assertEqual(run("When is the AI101 exam?", f)["status"], "ungrounded")

    def test_invented_credits_are_caught(self):
        f = script(tool_reply(call("get_course_info", {"course_id": "AI101"})),
                   text("AI101 is worth 9 credits."), text("AI101 is worth 5 credits."))
        r = run("How many credits is AI101?", f)
        self.assertEqual(r["status"], "ok")
        self.assertIn("5 credits", r["answer"])

    def test_todays_date_and_day_counts_accepted(self):
        f = script(tool_reply(call("days_until", {"date": "2026-12-18"})),
                   text("That is 4 days from today (2026-12-14)."))
        self.assertEqual(run("How many days until 2026-12-18?", f)["status"], "ok")

    def test_past_date_uses_positive_days(self):
        f = script(tool_reply(call("days_until", {"date": "2026-12-11"})), text("2026-12-11 was 3 days ago."))
        self.assertEqual(run("How many days since 2026-12-11?", f)["status"], "ok")

    def test_answers_without_tool_use_are_not_checked(self):
        r = run("What is a syllabus?", script(text("A syllabus lists topics, e.g. 12 weeks of lectures.")))
        self.assertEqual(r["status"], "ok")


if __name__ == "__main__":
    unittest.main()
