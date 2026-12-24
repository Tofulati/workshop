import subprocess
from pathlib import Path


def git(cwd, *args):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, errors="replace")
    if r.returncode:
        raise RuntimeError(r.stderr or r.stdout)
    return r.stdout


def location(repo, name):
    return Path(repo) / ".workshop" / "worktrees" / name


def create(repo, name):
    path = location(repo, name)
    git(repo, "worktree", "add", "-b", f"workshop/{name}", str(path), "HEAD")
    return path


def commit(path, message):
    git(path, "add", "-A")
    if git(path, "status", "--porcelain"):
        git(path, "commit", "-m", message)


def diff(repo, name):
    return git(repo, "diff", f"HEAD...workshop/{name}")


def merge(repo, name):
    try:
        git(repo, "merge", "--no-ff", "--no-edit", f"workshop/{name}")
    except RuntimeError:
        subprocess.run(["git", "merge", "--abort"], cwd=repo, capture_output=True)
        raise


def remove(repo, name):
    git(repo, "worktree", "remove", "--force", str(location(repo, name)))
    git(repo, "branch", "-D", f"workshop/{name}")
