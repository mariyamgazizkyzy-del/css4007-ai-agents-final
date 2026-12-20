## Week 15 Progress Report

## Completed Work

Focused on reliability and guardrails of the tool-calling agent. Added `tests/test_week15_reliability.py` with 11 tests covering: prompt injection inside tool results (the text stays data, never reaches the system prompt or the tool list), a model that obeys an injection and asks for a dangerous tool (the tool is not executed), path-like arguments, repeated invalid tool arguments, repeated lookups of an unknown course, endless tool loops, more than four tool calls in one reply, LLM rate limit, LLM failure in the middle of a run, an empty final answer, and log consistency. Fixed the execution log so that tool arguments are always recorded as objects. The guardrail tests and the log fix were written and committed on 6 December (f84a92a); on 13 December I documented the guardrails in the README.

## Important Commits

- Commit hash: f84a92a
- Description: Add reliability and guardrail tests, make log arguments consistent
- Link: https://github.com/mariyamgazizkyzy-del/css4007-ai-agents-final/commit/f84a92a

- Commit hash: b841561
- Description: Document guardrails in README
- Link: https://github.com/mariyamgazizkyzy-del/css4007-ai-agents-final/commit/b841561

## Current Functionality

The agent selects tools, validates their arguments in code, executes only registered read-only tools, and stops safely on step limits, repeated tool failures, LLM errors, and empty answers. Unknown or dangerous tool names and malformed arguments are rejected before execution. Course questions that the model tries to answer without tools are refused after one reminder. Every run is logged with the tools called, their arguments, outcomes, and the final status.

## Problems Encountered

In the real runs of week 14 the log showed tool arguments as a JSON string for a failed lookup (CS999) but as an object for successful calls, which makes the log inconsistent and harder to read.

## Solutions

Added a small `_parse_args` helper in `uniplan/agent.py`: valid JSON arguments are logged as objects, invalid ones as a shortened raw string. Added a test that checks the logged arguments of a failed lookup.

## What I Learned

Guardrails have to be enforced by code that does not depend on the model: argument validation, a fixed list of tools, step limits, and keeping untrusted text in tool messages only. Testing failure paths with a scripted mock model makes these guarantees repeatable.

## Next Week

Run the whole test suite, record the results in the evaluation report, analyze any failures, and update the documentation.
