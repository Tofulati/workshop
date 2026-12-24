"""Whole-flow tests with a scripted model. Ollama is not needed."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from workshop import models
from workshop.cli import init
from workshop.config import load_config
from workshop.orchestrator import build_orchestrator
from workshop.skills import load_skill
from workshop.tools import make_tools
from workshop.worktree import git

os.environ.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
                  GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com",
                  PYTHONDONTWRITEBYTECODE="1")


def call(name, **args):
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": name}])


class Scripted:
    def __init__(self, review_ok):
        self.review_ok = review_ok

    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        system, last = messages[0].content, messages[-1]
        if "You are an orchestrator" in system:
            if isinstance(last, ToolMessage):
                return AIMessage(last.content)
            return call("delegate", tasks=["a", "b"])
        if "You review" in system:
            return call("finish", success=self.review_ok, summary="reviewed")
        if isinstance(last, ToolMessage):
            return call("finish", success=True, summary="done")
        return call("write_file", path=f"{messages[1].content}.txt", content="x\n")


class workshopTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name).resolve()
        (self.repo / "test_ok.py").write_text(
            "import unittest\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        pass\n")
        init(load_config(self.repo))
        git(self.repo, "add", "test_ok.py")
        git(self.repo, "commit", "-m", "tests")

    def run_graph(self, answer, review_ok=True):
        config = {"configurable": {"thread_id": "t"}}
        with patch.object(models, "model", lambda cfg: Scripted(review_ok)):
            app = build_orchestrator(load_config(self.repo)).compile(checkpointer=InMemorySaver())
            state = app.invoke({"messages": [HumanMessage("do a and b")]}, config)
            if "__interrupt__" in state:
                state = app.invoke(Command(resume=answer), config)
        return state["messages"][-1].content

    def merged(self):
        return [(self.repo / f"{n}.txt").exists() for n in "ab"]

    def test_merges_approved_tasks(self):
        self.run_graph("all")
        self.assertEqual(self.merged(), [True, True])

    def test_you_can_refuse(self):
        self.assertIn("not merged", self.run_graph("none"))
        self.assertEqual(self.merged(), [False, False])

    def test_reviewer_can_block(self):
        self.assertIn("failed", self.run_graph("all", review_ok=False))
        self.assertEqual(self.merged(), [False, False])

    def test_default_skills_have_the_right_tools(self):
        cfg = load_config(self.repo)
        self.assertIn("write_file", load_skill(cfg, "execute")["tools"])
        self.assertNotIn("write_file", load_skill(cfg, "review")["tools"])

    def test_tools_stay_inside_the_project(self):
        tools = {t.name: t for t in make_tools(self.repo)}
        with self.assertRaises(ValueError):
            tools["read_file"].invoke({"path": "../x"})


if __name__ == "__main__":
    unittest.main()
