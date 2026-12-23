import os
import tempfile
from pathlib import Path

from worktree import git

os.environ.update(GIT_AUTHOR_NAME="test", GIT_AUTHOR_EMAIL="test@example.com",
                  GIT_COMMITTER_NAME="test", GIT_COMMITTER_EMAIL="test@example.com",
                  PYTHONDONTWRITEBYTECODE="1")


def make_repo(case):
    folder = tempfile.TemporaryDirectory()
    case.addCleanup(folder.cleanup)
    repo = Path(folder.name).resolve()
    (repo / ".gitignore").write_text(".worktrees/\n__pycache__/\n")
    (repo / "test_ok.py").write_text(
        "import unittest\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        pass\n")
    git(repo, "init")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "start")
    return repo