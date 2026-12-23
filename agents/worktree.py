import subprocess
from pathlib import Path

def git(cwd, *args):
    """Git command prefix."""
    r = subprocess.run(["git", *args],
                       cwd=cwd,
                       capture_output=True,
                       text=True)
    if r.returncode:
        raise RuntimeError(r.stderr or r.stdout)

    return r.stdout

def create(repo, name):
    """Create new worktree branch."""
    path = Path(repo).resolve() / ".worktrees" / name
    git(repo, "worktree", "add", "-b", name, str(path), "HEAD")

    return path

def commit(path, message):
    """Write a commit message and commit to branch."""
    git(path, "add", "-A")
    if git(path, "status", "--porcelain"):
        git(path, "commit", "-m", message)

def diff(repo, name):
    """Get repo differences."""
    return git(repo, "diff", f"HEAD...{name}")

def merge(repo, name):
    """Merge git repos together"""
    git(repo, "merge", "--no-ff", "--no-edit", name)

def remove(repo, name):
    git(repo, "worktree", "remove", "--force", f".worktrees/{name}")
    git(repo, "branch", "-D", name)