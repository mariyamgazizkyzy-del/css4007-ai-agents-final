import sys

from uniplan.agent import run_agent
from uniplan.llm import LLMClient, LLMError


def main():
    goal = " ".join(sys.argv[1:])
    try:
        llm = LLMClient()
    except LLMError as e:
        print(f"Config error: {e}")
        return 1
    result = run_agent(goal, llm)
    print(result["answer"])
    print(f"[status: {result['status']}, tool calls: {len(result['tool_calls'])}]")
    return 0 if result["status"] == "ok" else 2


if __name__ == "__main__":
    sys.exit(main())
