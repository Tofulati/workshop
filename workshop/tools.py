import shlex
import subprocess
import sys
from pathlib import Path

from langchain_core.tools import tool


def make_tools(root):
    root = Path(root).resolve()

    def safe(path):
        target = (root / path).resolve()
        if not target.is_relative_to(root) or ".git" in target.relative_to(root).parts:
            raise ValueError(f"path not allowed: {path}")
        return target

    @tool
    def list_files(path: str = ".") -> str:
        """List the entries in a directory."""
        return "\n".join(sorted(p.name for p in safe(path).iterdir())) or "(empty)"

    @tool
    def read_file(path: str) -> str:
        """Read a text file."""
        return safe(path).read_text()[:8000] or "(empty)"

    @tool 
    def write_file(path: str, content: str) -> str:
        """Create or overwrite a file."""
        target = safe(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)

        return f"wrote {path}"

    @tool
    def edit_file(path: str, old: str, new: str) -> str:
        """Replace one exact piece of text in a file. Prefer this for existing files."""
        target = safe(path)
        text = target.read_text()
        if text.count(old) != 1:
            return f"error: old text found {text.count(old)} times, it must be exactly once"
        target.write_text(text.replace(old, new))
        return f"edited {path}"

    @tool
    def run_python(arguments: str) -> str:
        """Run Python. Give only the arguments, without the word python, e.g. '-m unittest'."""
        parts = shlex.split(arguments)
        if parts and parts[0] in ("python", "python3"):
            parts = parts[1:]
        r = subprocess.run([sys.executable, *parts], 
                           cwd=root,
                           capture_output=True,
                           text=True,
                           timeout=60
                           )

        return f"exit {r.returncode}\n{(r.stdout + r.stderr)[-6000:]}"

    return [list_files, read_file, write_file, edit_file, run_python]
