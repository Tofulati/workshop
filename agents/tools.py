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
        """List the entires in a directory."""
        return "\n".join(sorted(p.name for p in safe(path).iterdir())) or "(empty)"

    @tool
    def read_file(path: str) -> str:
        """Read a text file."""
        return safe(path).read_text()[:8000] or "(empty)"

    return [list_files, read_file]