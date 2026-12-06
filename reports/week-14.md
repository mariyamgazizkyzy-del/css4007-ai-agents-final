## Week 14 Progress Report

## Completed Work

Ran complete agent workflows with the real model and checked them against the logs: a single-tool question, a multi-step question (course info, then days until the exam), a question without tools, an unknown course, and a request to perform an unauthorized action. Updated `README.student.md` with the architecture, tool permissions, limits, and how to run the tests. Reviewed error handling for tool failures, invalid arguments, LLM failures, and limits.

## Important Commits

- Commit hash: cd47b03
- Description: Document agent workflow and finish error handling review
- Link: https://github.com/mariyamgazizkyzy-del/css4007-ai-agents-final/commit/cd47b03

## Current Functionality

The agent completes the full workflow: validate input, let the LLM choose a tool, validate arguments, execute the tool, return the result to the LLM, verify the answer against the tool results, and log the run. It stops safely on step or tool call limits, on repeated tool errors, and when the LLM is unavailable. The automated test suite covers tool selection, argument validation, unauthorized requests, unknown data, limits, grounding, and LLM failures.

## Problems Encountered

Describe here what you actually saw in your real runs (for example a model that did not call a tool, a rate limit, or a wrong answer) and how you handled it.

## Solutions

Describe the fix you applied for each problem above (for example selecting a model with tool support, retrying after a rate limit, or tightening the prompt).

## What I Learned

A working agent needs more than a prompt: validated tools, limits, a way to detect unsupported answers, and logs that show what really happened.

## Next Week

Reliability and guardrails: more failure-case tests, prompt injection checks, and cleaning up the documentation before the evaluation week.
