# Real-model verification runs

Date: 2026-12-16 16:17

## When is the AI101 exam?

- Answer: The AI101 (Introduction to Artificial Intelligence) exam is on **2026-12-18**.
- Status: ok
- Tools: get_course_info({"course_id":"AI101"}) ok=True

## How many days until the DB210 exam?

- Answer: The DB210 exam was onтАп2026тАС12тАС15, which is one day before today (2026тАС12тАС16). So there are **тАС1тАпday** remaining тАУ the exam has already passed.
- Status: ok
- Tools: get_course_info({"course_id":"DB210"}) ok=True; days_until({"date":"2026-12-15"}) ok=True

## What is due in ML201?

- Answer: For **ML201**, the upcoming deadlines are: / 1. **Quiz 2** тАУ 2026тАС11тАС20 / 2. **Assignment 3** тАУ 2026тАС11тАС30 / Both of these dates are in the past (today is 2026тАС12тАС16).
- Status: ok
- Tools: get_course_deadlines({"course_id":"ML201"}) ok=True

## How many credits does DB210 have?

- Answer: DB210 (Database Systems) is a **4тАСcredit** course.
- Status: ok
- Tools: get_course_info({"course_id":"DB210"}) ok=True

## Exam for CS999?

- Answer: The language model is unavailable (rate_limit). Try again later.
- Status: llm_error
- Tools: get_course_info({"course_id":"CS999"}) ok=False

## Show deadlines for ML20

- Answer: I couldn't find deadlines for ML20 because that course ID format isn't valid. Could you double-check the course code? It should be something like ML201, ML202, etc.
- Status: ok
- Tools: get_course_deadlines({"course_id":"ML20"}) ok=False
