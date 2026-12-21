# UniPlan Agent (CSS 4007 final project, level C)

## Setup
1. Python 3.10+ (standard library only, no `pip install`).
2. Copy `.env.example` to `.env` and fill `LLM_API_KEY`, `LLM_MODEL` (optional `LLM_BASE_URL`). Never commit `.env`.

## Run
```
python main.py "When is the AI101 exam?"
python main.py "What is due in ML201?"
python -m unittest discover -s tests -v
```

## Structure
- `uniplan/llm.py` — LLM client (timeout, retries, typed errors)
- `uniplan/prompts.py` — prompt with JSON schema
- `uniplan/validate.py` — input and structured-output validation
- `uniplan/data.py` — dataset access functions
- `uniplan/agent.py` — Week 13 agent loop: LLM picks tools → validate args → execute → result back to LLM → grounded answer (bounded by `max_steps`)
- `uniplan/tools.py` — tool schemas (`get_course_info`, `get_course_deadlines`, `days_until`), strict argument validation, safe dispatch
- `uniplan/assistant.py` — Week 12 intent pipeline (kept for reference and its tests)
- `data/courses.json` — sample course data
- `tests/` — automated tests (mocked LLM)

## Status
- Week 11: LLM client, first request.
- Week 12: dataset, prompts, structured output, validation, core pipeline.
- Week 13: three tools registered with the LLM, LLM-selected tool calls, argument validation, tool error handling, tool execution log in `logs/run.jsonl`.
- Week 14: complete tool-calling workflow and tool error handling polish.
- Week 15: reliability and guardrails (injection, limits, repeated failures, unauthorized tools).
- Week 16: evaluation with the real model and a grounding check of the final answer (dates, credits, day counts).
- Week 17: final submission. The project runs as a Python application; 65 automated tests (mocked LLM) pass with `python -m unittest discover -s tests -v`. The agent was also run with a real model on 20 December 2026 (see `reports/week-17.md` and `reports/evaluation-report.md`).

## Reports
Weekly reports are in `reports/week-10.md` to `reports/week-17.md`; the final report is `reports/final-report.md` and the evaluation is `reports/evaluation-report.md`.

## Guardrails

- **Tool permissions:** the agent can only call the three read-only tools registered in `uniplan/tools.py`. A tool name that is not in the registry is rejected in code, so a model request alone cannot run anything else.
- **Argument validation:** every tool call is validated (course code format, ISO date, no extra arguments, valid JSON) before execution; malformed arguments are rejected.
- **Limits:** at most 5 LLM steps per request and 4 tool calls per step. When the limit is reached the run stops with status `step_limit`.
- **Grounding:** a question that mentions a course code must be answered from tool results. If the model answers without calling a tool, it is reminded once; if it still does not, the agent refuses (`ungrounded`).
- **Prompt injection:** text returned by tools is passed to the model only as tool messages, never as system instructions, and no tool can write, delete, or run commands.
- **Failure handling:** LLM errors (rate limit, server error, timeout) end the run with a clear status; an empty answer is reported as invalid output; tool errors are returned to the model as data.
- **Logs:** each run is appended to `logs/run.jsonl` with the goal, tool calls with arguments and outcomes, and the final status; secrets are redacted.
- **Tests:** guardrail scenarios are in `tests/test_week15_reliability.py` (injection, repeated failures, unauthorized tool, limits); the full suite runs with `python -m unittest discover -s tests -v`.
