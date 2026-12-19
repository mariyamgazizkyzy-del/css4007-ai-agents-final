import json
import os
from datetime import datetime, timezone

DEFAULT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "courses.json")


def load_courses(path=DEFAULT_PATH):
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    if not isinstance(raw, dict) or not isinstance(raw.get("courses"), dict):
        raise ValueError("courses.json has no 'courses' object")
    return raw["courses"]


def get_course_info(course_id, courses):
    c = courses.get(course_id)
    if not c:
        return {"error": f"Course {course_id} not found"}
    return {"course_id": course_id, "title": c["title"], "credits": c["credits"],
            "exam_date": c["exam_date"]}


def get_course_deadlines(course_id, courses):
    c = courses.get(course_id)
    if not c:
        return {"error": f"Course {course_id} not found"}
    return {"course_id": course_id, "deadlines": sorted(c["deadlines"], key=lambda d: d["date"])}


def days_until(iso_date, today=None):
    """Whole days from today (UTC date) to an ISO date. Negative = in the past."""
    from datetime import date
    today = today or datetime.now(timezone.utc).date()
    return (date.fromisoformat(iso_date) - today).days
