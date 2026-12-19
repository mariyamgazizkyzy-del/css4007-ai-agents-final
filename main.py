"""CLI: python main.py "When is the AI101 exam?"  (or run without arguments for a prompt)."""
import sys

from uniplan.agent import run_agent
from uniplan.llm import load_env_file
from uniplan.logger import append_log


def ask(question):
    return run_agent(question, logger=append_log)["answer"]


if __name__ == "__main__":
    load_env_file()
    arg = " ".join(sys.argv[1:])
    print(ask(arg if arg else input("Question: ")))
