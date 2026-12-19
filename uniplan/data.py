"""Dataset access functions."""
import json
import os

_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "courses.json")


def load_courses(path=_PATH):
    with open(path, encoding="utf-8") as f:
        return {c["code"]: c for c in json.load(f)["courses"]}


def get_course(code, courses=None):
    return (courses or load_courses()).get(code)
