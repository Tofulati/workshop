from pathlib import Path

import yaml

DEFAULTS = Path(__file__).parent / "defaults"
TOOL_NAMES = {"list_files", "read_file", "write_file", "edit_file", "run_python"}

def load_skill(cfg, name):
    """A project's own skill wins over the packaged default."""

    path = cfg.home / "skills" / f"{name}.md"
    if not path.exists():
        path = DEFAULTS / f"{name}.md"
    text = path.read_text(encoding="utf-8")
    parts = text.split("---", 2)
    if not text.startswith("---") or len(parts < 3):
        raise ValueError(f"{path}: needs a header between two --- lines")
    skill = {"tools": [], **(yaml.safe_load(parts[1]) or {}), "body": parts[2].strip()}
    unknown = set(skill["tools"]) - TOOL_NAMES
    if unknown:
        raise ValueError(f"{path}: unknown tools {sorted(unknown)}")

    return skill