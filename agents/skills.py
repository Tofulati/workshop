from pathlib import Path
import yaml

def load_skill(name):
    path = Path(__file__).parent / "skills" / f"{name}.md"
    _, header, body = path.read_text().split("---", 2)

    return {**yaml.safe_load(header), "body": body.strip()}