import os
import subprocess
import sys
from pathlib import Path

from langchain_ollama import ChatOllama

from agent import run_agent
from tools import make_tools

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"   # avoid stale cached code between runs

ROOT = Path(__file__).resolve().parent.parent / "playground"
SYSTEM = ("You are a coding agent. Read the files, fix the code, run the tests, "
          "then call finish. Do not edit test files.")

llm = ChatOllama(model="qwen3.5:4b", temperature=0, num_ctx=8192)


def tests_pass():
    r = subprocess.run([sys.executable, "-m", "unittest"], cwd=ROOT, capture_output=True)
    return r.returncode == 0


def test_files():
    return {p.name: p.read_text() for p in ROOT.glob("test_*.py")}


def trial(max_steps):
    before = test_files()
    print(f"\n--- max_steps={max_steps} ---")
    print("tests pass before:", tests_pass())
    result = run_agent(llm, make_tools(ROOT), SYSTEM, "Make the tests pass.", max_steps)
    print("agent says:       ", result)
    print("tests pass after: ", tests_pass())
    print("tests unedited:   ", test_files() == before)


trial(2)    # limit check first, while the bug is still there
trial(25)   # the real attempt