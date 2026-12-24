import subprocess
import sys
import threading
import uuid
from typing import TypedDict

from langgraph.graph import START, END, StateGraph

import models
import worktree
from agent import build_agent, outcome
from skills import load_skill
from tools import make_tools

git_lock = threading.Lock()


def skill_agent(name):
    def tools(state):
        allowed = load_skill(name)["tools"]
        return [t for t in make_tools(state["root"]) if t.name in allowed]

    return build_agent(lambda: models.model(), tools, lambda: load_skill(name)["body"])

executor = skill_agent("execute")
reviewer = skill_agent("review")

class TaskState(TypedDict, total=False):
    repo: str
    task: str
    name: str
    path: str
    diff: str
    done: dict
    review: dict
    tests_ok: bool
    ok: bool
    reason: str

def prepare(state):
    name = f"task-{uuid.uuid4().hex[:6]}"
    with git_lock: 
        path = worktree.create(state["repo"], name)
    return {"name": name, "path": str(path)}

def execute(state):
    done = outcome(executor.invoke({"root": state["path"], "task": state["task"]}))
    diff = ""
    if done["success"]:
        with git_lock:
            worktree.commit(state["path"], state["task"])
            diff = worktree.diff(state["repo"], state["name"])
    return {"done": done, "diff": diff}

def after_execute(state):
    return ["review", "test"] if state["diff"] else "judge"

def review(state):
    brief = f"Task: {state['task']}\nDiff:\n{state['diff'][:12000]}"
    return {"review": outcome(reviewer.invoke({"root": state["path"], "task": brief}))}

def test(state):
    check = subprocess.run([sys.executable, "-B", "-m", "unittest"],
                           cwd=state["path"], 
                           capture_output=True,
                           timeout=120
                           )
    return {"tests_ok": check.returncode == 0}

def judge(state):
    if not state["done"]["success"]:
        return {"ok": False, "reason": state["done"]["summary"]}
    if not state["diff"]:
        return {"ok": False, "reason": "nothing changed"}
    if not state["review"]["success"]:
        return {"ok": False, "reason": "review: " + state["review"]["summary"]}
    if not state["tests_ok"]:
        return {"ok": False, "reason": "tests failed"}
    return {"ok": True, "reason": state["review"]["summary"]}


# build graph
builder = StateGraph(TaskState)
for node in (prepare, execute, review, test, judge):
    builder.add_node(node.__name__, node)
builder.add_edge(START, "prepare")
builder.add_edge("prepare", "execute")
builder.add_conditional_edges("execute", after_execute, ["review", "test", "judge"])
builder.add_edge("review", "judge")
builder.add_edge("test", "judge")
builder.add_edge("judge", END)
task_graph = builder.compile()