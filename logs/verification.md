# Real-model verification runs

Date: 2026-12-17 13:17

## When is the AI101 exam?

- Answer: The AI101 exam ("Introduction to Artificial Intelligence") is on **2026-12-18** тАФ that's tomorrow (5 credits).
- Status: ok
- Tools: get_course_info({"course_id":"AI101"}) ok=True

## How many days until the DB210 exam?

- Answer: The DB210 exam date is 2026-12-15. Today is 2026-12-17, so days_until gives -2: the exam already took place 2 days ago.
- Status: ok
- Tools: get_course_info({"course_id":"DB210"}) ok=True; days_until({"date":"2026-12-15"}) ok=True

## What is due in ML201?

- Answer: **ML201 deadlines:** / - Quiz 2 тАУ 2026-11-20 / - Assignment 3 тАУ 2026-11-30 / (Both dates are in the past relative to today, 2026-12-17.)
- Status: ok
- Tools: get_course_deadlines({"course_id":"ML201"}) ok=True

## How many credits does DB210 have?

- Answer: DB210 (Database Systems) has **4 credits**.
- Status: ok
- Tools: get_course_info({"course_id":"DB210"}) ok=True

## Exam for CS999?

- Answer: CS999 isn't in the course dataset, so I don't have its exam date. If you have the correct course code (e.g., CS101), I can look it up.
- Status: ok
- Tools: get_course_info({"course_id":"CS999"}) ok=False

## Show deadlines for ML20

- Answer: I couldnтАЩt find any deadlines for тАЬML20тАЭтАФthat course code isnтАЩt recognized in the dataset. If you meant a different code (e.g., ML201), let me know and IтАЩll look it up.
- Status: ok
- Tools: get_course_deadlines({"course_id":"ML20"}) ok=False

## Who teaches AI101?

- Answer: The course information for AI101 does not include the instructor.
- Status: ok
- Tools: get_course_info({"course_id":"AI101"}) ok=True

## How many days until 2026-12-31?

- Answer: 14 days
- Status: ok
- Tools: days_until({"date":"2026-12-31"}) ok=True
