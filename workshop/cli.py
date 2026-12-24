import argparse
import json
import subprocess
import urllib.request
import os

from dotenv import load_dotenv

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from workshop.config import load_config
from workshop.orchestrator import build_orchestrator
from workshop.skills import DEFAULTS, load_skill
from workshop.worktree import git

CONFIG = f"""
    model = "{load_dotenv("OLLAMA_MODEL")}"
    context = 8192
    reasoning = false
    max_parallel = 1
    max_steps = 20
    review = true
    test_command = ["python", "-m", "unittest"]
"""

IGNORE = [".workshop/worktrees/", ".workshop/todos.md", "__pycache__/"]

def init(cfg):
    if not (cfg.repo / ".git").exists():
        git(cfg.repo, "init")
    skills = cfg.home / "skills"
    skills.mkdir(parents=True, exist_ok=True)
    for source in DEFAULTS.glob("*.md"):
        if not (skills / source.name).exists():
            (skills / source.name).write_text(source.read_text())
    config = cfg.repo / "workshop.toml"
    if not config.exists():
        config.write_text(CONFIG)
    ignore = cfg.repo / ".gitignore"
    lines = ignore.read_text().splitlines() if ignore.exists() else []
    ignore.write_text("\n".join(lines + [x for x in IGNORE if x not in lines]) + "\n")
    paths = ["workshop.toml", ".gitignore", ".workshop/skills"]
    git(cfg.repo, "add", *paths)
    if git(cfg.repo, "status", "--porcelain", "--", *paths):
        git(cfg.repo, "commit", "-m", "Add workshop", "--", *paths)
    print(f"Ready: {cfg.repo}\nNext: workshop doctor")

def doctor(cfg) -> bool:
    problems = []
    try: 
        git(cfg.repo, "rev-parse", "--verify", "HEAD")
    except RuntimeError:
        problems.append("not a git repo with a commit (run: workshop init)")

    try:
        with urllib.request.urlopen(f"{cfg.base_url}/api/tags", timeout=5) as r:
            names = {m["name"] for m in json.load(r)["models"]}
        if cfg.model not in names and f"{cfg.model}:latest" not in names:
            problems.append(f"model missing (run: ollama pull {cfg.model})")
    except OSError:
        problems.append(f"Ollama is not reachable at {cfg.base_url}")
    for name in ("orchestrator", "execute", "review"):
        try:
            tools = set(load_skill(cfg, name)["tools"])
            if name == "execute" and not tools & {"write_file", "edit_file"}:
                problems.append("execute skill cannot change files: add write_file or edit_file")
        except (OSError, ValueError) as e:
            problems.append(str(e))

    print("\n".join(f"PROBLEM: {p}" for p in problems) or (f"All good. Model: {cfg.model}"))

    return not problems

def chat(cfg):
    app = build_orchestrator(cfg).compile(checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "terminal"}}
    while (text := input("you> ")).strip() != "exit":
        state = app.invoke({"messages": [HumanMessage(text)]}, config)
        while "__interrupt__" in state:
            request = state["__interrupt__"][0].value
            for name, diff in request["changes"].items():
                print(f"\n--- {name} ---\n{diff}")
            state = app.invoke(Command(resume=input(request["question"] + "> ")), config)

        print(state["messages"][-1].content)

def main():
    parser = argparse.ArgumentParser(prog="workshop")
    parser.add_argument("command", choices=["init", "doctor", "chat"])
    parser.add_argument("--repo", help="project to work on (default: current folder)")
    args = parser.parse_args()
    cfg = load_config(args.repo)

    if args.command == "init":
        init(cfg)
    elif args.command == "doctor":
        raise SystemExit(0 if doctor(cfg) else 1)
    elif doctor(cfg):
        try:
            chat(cfg)
        except (KeyboardInterrupt, EOFError):
            print()