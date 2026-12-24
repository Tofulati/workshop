import os
import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path


@dataclass
class Config:
    repo: Path
    model: str = os.getenv("OLLAMA_MODEL")
    base_url: str = "http://localhost:11434"
    context: int = 8192
    reasoning: bool = False
    max_parallel: int = 1
    max_steps: int = 20
    review: bool = True
    test_command: list[str] = field(default_factory=lambda: ["python", "-m", "unittest"])

    @property
    def home(self):
        return self.repo / ".workshop"

def load_config(repo=None) -> Config:
    repo = Path(repo or os.getenv("WORKSHOP_REPO") or Path.cwd()).expanduser().resolve()
    path = repo / "workshop.toml"
    data = tomllib.loads(path.read_text()) if path.exists() else {}
    unknown = set(data) - ({f.name for f in fields(Config)} - {"repo"})
    if unknown:
        raise ValueError(f"unknown settings in {path}: {sorted(unknown)}")
    if os.getenv("OLLAMA_MODEL"):
        data["model"] = os.environ["OLLAMA_MODEL"]

    return Config(repo=repo, **data)