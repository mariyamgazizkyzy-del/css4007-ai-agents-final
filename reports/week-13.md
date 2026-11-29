## Week 13 Progress Report

## Completed Work

Replaced the fixed "intent JSON, then hard-coded lookup" pipeline from week 12 with a real tool-calling agent. Added `src/tools.mjs`: three tools (`get_course_info`, `get_course_deadlines`, `days_until`) with JSON schemas that are registered with the LLM, a strict validator for each tool's arguments (JSON object, no extra fields, course id format, real calendar date) and a safe dispatcher that never throws. Added `src/agent.mjs`: the loop sends the question and the tool schemas to the LLM, executes the tool calls the model chose, returns each result to the model as a `tool` message, and repeats until the model gives a final answer. The loop is bounded (`maxSteps`, at most 4 tool calls per step). Added a tool-calling system prompt in `src/prompts.mjs`, switched the CLI (`src/index.mjs`) to the agent, and extended the execution log with every tool call (tool, arguments, result or error). Added `tests/week13-tools.test.mjs` with 18 tests; the whole suite is now 51 tests, all passing with a mocked LLM.

## Important Commits

- Commit hash: abaaa7d
- Description: Add LLM tool calling: tool schemas, argument validation, agent loop, tool execution log, week 13 tests
- Link: https://github.com/mariyamgazizkyzy-del/css4007-ai-agents-final/commit/abaaa7d

## Current Functionality

`node src/index.mjs "When is the AI101 exam?"` now lets the model choose `get_course_info`; the code validates the arguments, runs the tool on `data/courses.json`, and the model writes the answer from the real result. Deadline questions use `get_course_deadlines`, and date arithmetic goes through `days_until` (code, not the model). The model can chain tools over several steps, e.g. look up an exam date and then compute the days left. General questions such as "What is a syllabus?" are answered without any tool. Unknown courses return a tool error that the model reports instead of inventing data. Unknown tool names, malformed JSON arguments, extra or wrong-typed arguments, a tool that throws, an API failure and an endless tool loop are all handled without crashing. Every request is appended to `logs/run.jsonl` with its tool calls.

## Problems Encountered

Models can answer a course question from memory without calling any tool, which is the same failure seen in week 12 with the free OpenRouter model. A model can also send tool arguments that are not valid JSON, contain extra fields, or name a tool that does not exist, and it can keep calling tools forever. Tool-calling messages have a strict format (the assistant message with `tool_calls` must be followed by `tool` messages with the same `tool_call_id`).

## Solutions

If the question contains a course code and the model answers without a tool, the agent adds a reminder once; if the model still does not use a tool, the agent refuses to answer instead of showing an ungrounded answer (status `ungrounded`). Arguments are validated in code before execution, and validation or tool errors are returned to the model as the tool result so it can report them. Tool names are checked with `Object.hasOwn`, so names like `toString` or `__proto__` are rejected. The loop stops after `maxSteps`. The model's own assistant message is stored unchanged in the history so the `tool_call_id` values match. All of this is covered by tests with a scripted mock LLM.

## What I Learned

How function calling works end to end: the model only proposes a tool call; my code validates and executes it and sends the result back, and the final answer is generated from that result. Model output and tool arguments are untrusted input and must be validated like any other external input. A bounded loop and a "no tool, no answer" guard are needed so the agent cannot invent facts or run forever. Scripting a mock LLM makes agent behaviour reproducible in tests.

## Next Week

Complete the tool-calling workflow (week 14): run the agent against the real model and record results, improve tool error handling and messages for the user, and keep expanding tests for edge cases such as several courses in one question.

