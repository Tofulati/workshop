"""One task: prepare -> execute -> (review + test in parallel) -> judge."""
import subprocess
import sys
import threading
import uuid
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from workshop import models, worktree
from workshop.agent import build_agent, outcome
from workshop.skills import load_skill
from workshop.tools import make_tools


class TaskState(TypedDict, total=False):
    task: str
    name: str
    path: str
    diff: str
    done: dict
    review: dict
    tests_ok: bool
    test_output: str
    ok: bool
    reason: str


def build_task_graph(cfg):
    git_lock = threading.Lock()

    def skill_agent(name):
        def tools(state):
            allowed = load_skill(cfg, name)["tools"]
            return [t for t in make_tools(state["root"]) if t.name in allowed]

        return build_agent(lambda: models.model(cfg), tools,
                           lambda: load_skill(cfg, name)["body"], cfg.max_steps)

    executor = skill_agent("execute")
    reviewer = skill_agent("review")

    def prepare(state):
        name = f"task-{uuid.uuid4().hex[:6]}"
        with git_lock:
            path = worktree.create(cfg.repo, name)
        return {"name": name, "path": str(path)}

    def execute(state):
        done = outcome(executor.invoke({"root": state["path"], "task": state["task"]}))
        diff = ""
        if done["success"]:
            with git_lock:
                worktree.commit(state["path"], state["task"])
                diff = worktree.diff(cfg.repo, state["name"])
        return {"done": done, "diff": diff}

    def after_execute(state):
        return ["review", "test"] if state["diff"] else "judge"

    def review(state):
        if not cfg.review:
            return {"review": {"success": True, "summary": "review turned off"}}
        brief = f"Task: {state['task']}\nDiff:\n{state['diff'][:6000]}"
        return {"review": outcome(reviewer.invoke({"root": state["path"], "task": brief}))}

    def test(state):
        command = [sys.executable if part == "python" else part for part in cfg.test_command]
        try:
            r = subprocess.run(command, cwd=state["path"], capture_output=True, text=True,
                               errors="replace", timeout=120)
        except (OSError, subprocess.TimeoutExpired) as e:
            return {"tests_ok": False, "test_output": str(e)}
        return {"tests_ok": r.returncode == 0, "test_output": (r.stdout + r.stderr)[-800:]}

    def judge(state):
        if not state["done"]["success"]:
            return {"ok": False, "reason": state["done"]["summary"]}
        if not state["diff"]:
            return {"ok": False, "reason": "nothing changed"}
        if not state["tests_ok"]:
            return {"ok": False, "reason": "tests failed: " + state["test_output"]}
        if not state["review"]["success"]:
            return {"ok": False, "reason": "review: " + state["review"]["summary"]}
        return {"ok": True, "reason": state["review"]["summary"]}

    builder = StateGraph(TaskState)
    for node in (prepare, execute, review, test, judge):
        builder.add_node(node.__name__, node)
    builder.add_edge(START, "prepare")
    builder.add_edge("prepare", "execute")
    builder.add_conditional_edges("execute", after_execute, ["review", "test", "judge"])
    builder.add_edge("review", "judge")
    builder.add_edge("test", "judge")
    builder.add_edge("judge", END)
    return builder.compile()
