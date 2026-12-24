"""The agent you talk in. Delegated tasks fan out, then merges wait for you."""

import threading
from typing import Annotated

from langchain_core.messages import SystemMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.types import Send, interrupt

from workshop import models, worktree
from workshop.flow import build_task_graph
from workshop.skills import load_skill


@tool
def delegate(tasks: list[str]) -> str:
    """Give coding tasks to worker agents. They run in parallel."""
    return "handled by the graph"

def build_orchestrator(cfg):
    task_graph = build_task_graph(cfg)
    slots = threading.Semaphore(max(cfg.max_parallel, 1))
    todos = cfg.home / "todos.md"

    @tool
    def read_todos() -> str:
        """Read the backlog."""
        return todos.read_text() if todos.exists() else "(empty)"

    @tool
    def add_todo(text: str) -> str:
        """Add an item to the backlog."""
        todos.parent.mkdir(exist_ok=True)
        with todos.open("a") as f:
            f.write(f"\n- [ ] {text}\n")

        return "added"

    def collect(old, new):
        return [] if new is None else (old or []) + new

    class State(MessagesState):
        results: Annotated[list, collect]

    def chat(state):
        llm = models.model(cfg).bind_tools([read_todos, add_todo, delegate])
        system = SystemMessage(load_skill(cfg, "orchestrator")["body"])

        return {"messages": [llm.invoke([system, *state["messages"]])]}

    def requested(message):
        tasks = []
        for c in message.tool_calls:
            if c["name"] == "delegate":
                given = c["args"].get("tasks") or []
                tasks += [given] if isinstance(given, str) else [str(t) for t in given]

        return tasks

    def route(state):
        last = state["messages"][-1]
        if not last.tool_calls:
            return END
        tasks = requested(last)

        return [Send("work", {"task": t}) for t in tasks] if tasks else "tools"

    def run_tools(state):
        by_name = {"read_todos": read_todos, "add_todo": add_todo}
        replies = []
        for call in state["messages"][-1].tool_calls:
            try:
                output = by_name[call["name"]].invoke(call["args"])
            except Exception as e:
                output = f"error: {e!r}"
            replies.append(ToolMessage(str(output), tool_call_id=call["id"]))

        return {"messages": replies}

    def work(job):
        try: 
            with slots:
                out = task_graph.invoke({"task": job["task"]})
        except Exception as e:
            out = {"task": job["task"], "name": "", "ok": False, "reason": str(e), "diff": ""}
        keys = {"task", "name", "ok", "reason", "diff"}

        return {"results": [{k: out.get(k, "") for k in keys}]}

    def mark_done(task):
        if todos.exists():
            todos.write_text(todos.read_text().replace(f"- [ ] {task}\n", f"- [x] {task}\n"))

    def merge(state):
        results = state["results"]
        passed = [r for r in results if r["ok"]]
        chosen = []

        if passed: 
            answer = interrupt({"question": "Merge which? all, none, or names separated by commas", "changes": {r["name"]: r["diff"][:4000] for r in passed}})
            answer = str(answer).strip().strip('"').lower()
            names = [n.strip() for n in answer.split(",")]
            chosen = [r for r in passed if answer == "all" or r["name"] in names]

        report = []
        for r in results:
            status = "failed: " + r["reason"] if not r["ok"] else "passed, not merged"
            if r in chosen:
                try:
                    worktree.merge(cfg.repo, r["name"])
                    worktree.remove(cfg.repo, r["name"])
                    mark_done(r["task"])
                    status = "merged"
                except RuntimeError as e:
                    status = f"merge failed: {e}"
            report.append(f"{r['name']} ({r['task']}): {status}")

        calls = state["messages"][-1].tool_calls
        replies = [ToolMessage("\n".join(report) if c["name"] == "delegate" else "skipped: call this again on its own", tool_call_id=c["id"]) for c in calls]

        return {"messages": replies, "results": None}

    builder = StateGraph(State)
    builder.add_node("chat", chat)
    builder.add_node("tools", run_tools)
    builder.add_node("work", work)
    builder.add_node("merge", merge)
    builder.add_edge(START, "chat")
    builder.add_conditional_edges("chat", route, ["tools", "work", END])
    builder.add_edge("tools", "chat")
    builder.add_edge("work", "merge")
    builder.add_edge("merge", "chat")

    return builder     