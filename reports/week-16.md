## Week 16 Progress Report

## Completed Work

Evaluated the project. Ran the full test suite and recorded the results and thirteen manual runs (five on 6 December, eight on 17 December) with the real model in `reports/evaluation-report.md`. Analyzed the failures that occurred during development and found one remaining weakness: the agent required tool use but did not check that the dates, credits, and day counts in the final answer match the tool results. Improved the implementation with a grounding check in `uniplan/agent.py`, written and committed on 13 December (7106860) and verified with the real model on 16 December (one rewrite request, then the status `ungrounded`) and added 6 tests in `tests/test_week16_grounding.py`. Updated the documentation.

## Important Commits

- Commit hash: fca7397
- Description: Record real-model verification runs after the grounding check (the grounding check itself is commit 7106860)
- Link: https://github.com/mariyamgazizkyzy-del/css4007-ai-agents-final/commit/fca7397

## Current Functionality

The agent selects tools, validates their arguments, executes real tool calls, returns the results to the model, and now also verifies that the numbers and dates in the final answer come from the tool results, today's date, or the question. The suite has 68 tests and all of them pass. The evaluation report lists the test cases, results, failure analysis, and limitations.

## Problems Encountered

The evaluation showed that a model could call a tool correctly and then still state a different date or number in its final text, and the code would accept it.

## Solutions

Added a check of ISO dates, credits, and day counts in the final answer. If a value is not supported, the model is asked once to rewrite the answer; if it is still not supported, the agent refuses with the status `ungrounded`. Today's date and values from the question are allowed so that correct answers are not rejected.

## What I Learned

Passing tests with a mock model prove that the code is correct, but I also have to run the agent with a real model and look at the logs. A check on the final answer is as important as validation of the tool calls.

## Next Week

Final submission: complete the final report and README, record the final commit hash, prepare the demonstration (including requests that need a different tool, invalid tool arguments, and missing information), and prepare for the technical defense.
