import subprocess, sys, time, os
from dotenv import load_dotenv
from langchain_ollama import ChatOllama
import worktree
from agent import run_agent
from skills import load_skill
from tools import make_tools

load_dotenv()

llm = ChatOllama(model=os.getenv("OLLAMA_MODEL"), temperature=0, num_ctx=8192)

def run_stage(skill_name, path, task):
    skill = load_skill(skill_name)
    tools = [t for t in make_tools(path) if t.name in skill["tools"]]
    print("stage:", skill_name)

    return run_agent(llm, tools, skill["body"], task)

def run_task(repo, task):
    name = f"task-{int(time.time())}"
    path = worktree.create(repo, name)
    done = run_stage("execute", path, task)

    if not done["success"]:
        return fail(path, done["summary"])

    worktree.commit(path, task)
    change = worktree.diff(repo, name)

    if not change:
        return fail(path, "nothing changed")

    review = run_stage("review", path, f"Task: {task}\nDiff:\n{change[:12000]}")

    if not review["success"]:
        return fail(path, review["summary"])

    check = subprocess.run([sys.executable, "-m", "unittest"], cwd=path)

    if check.returncode:
        return fail(path, "tests failed")

    print(change)
    if input("merge? [y/n] ").lower() != "y":
        return fail(path, "you rejected the commit")
    
    worktree.merge(repo, name)
    worktree.remove(repo, name)

    return True

def fail(path, reason):
    print("failed:", reason, "| keypt for inspection:", path)

    return False