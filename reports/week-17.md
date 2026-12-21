## Semester Week 17 Progress Report

## Completed Work

Prepared the final submission. The agent now runs as a Python application (`main.py` and the `uniplan` package); the earlier Node.js version was ported to Python with the same design: an LLM that selects tools, argument validation in code, real tool execution, tool results returned to the model, a grounding check on the final answer, and an execution log. I updated `reports/final-report.md` and `reports/evaluation-report.md` so that the setup commands, file names, and test commands describe the Python version. I ran the full Python test suite (65 tests, all passed on 21 December; six of them are new tests for log redaction, the dataset, date arithmetic and the command line) and corrected the test count in the reports. I updated the status section of `README.student.md` to cover weeks 11–17. On 20 December I ran the Python agent with a real model: the DB210 question was answered from `get_course_info` and `days_until` (exam on 2026-12-15, 5 days ago), CS999 was reported as not found without inventing data, and the ML201 question listed the two deadlines (2026-11-20 and 2026-11-30) as past. I also prepared the presentation for the defense, including the code of the tool registry, the safe tool dispatcher, and the agent loop, with a step-by-step demonstration of a multi-step request and of failure cases.

## Important Commits

- Commit hash: 32fed2b
- Description: Record the final commit hash in the final report
- Link: https://github.com/mariyamgazizkyzy-del/css4007-ai-agents-final/commit/32fed2b

- Commit hash: 1a6626f
- Description: Update all reports (proposal, weeks 10–17, final and evaluation reports) for the Python version
- Link: https://github.com/mariyamgazizkyzy-del/css4007-ai-agents-final/commit/1a6626f

## Current Functionality

UniPlan Agent answers questions about courses (credits, exam dates, deadlines, days until an exam). The LLM chooses one of three read-only tools (`get_course_info`, `get_course_deadlines`, `days_until`); the code validates the arguments, executes the tool on the course dataset, and returns the result to the model. Requests that need no data are answered directly. Unknown courses, invalid arguments, and failed tools are reported instead of invented, the number of steps is bounded (5 steps, 4 tool calls per step), and every run is logged to `logs/run.jsonl` with secrets redacted. The suite has 59 tests and all of them pass.

## Problems Encountered

After the port to Python, the reports still described the Node.js version (commands, file names such as `src/agent.mjs`, and `npm test`). The test count in the reports (68) also did not match the Python suite, which runs 59 tests.

## Solutions

I replaced the commands and file names with their Python equivalents and ran the Python suite to get the real number of tests. The evaluation report now says that the manual runs of 6 and 17 December were made with the Node.js version and that the suite was re-run in Python on 19 December.

## What I Learned

Documentation has to be checked against the code after every large change such as a port to another language; the numbers in a report should come from a fresh run, not from an earlier one. I also learned to explain the agent as a sequence: the code, not the model, validates arguments, runs tools, and checks that the final answer matches the tool results.

## Next Week

Final submission and defense on 22 December: record the final commit hash in `reports/final-report.md`, run the Python agent once more with the real model before the demonstration, and demonstrate the application, including a multi-step request, an unknown course, invalid arguments, and a request that needs no tool.
