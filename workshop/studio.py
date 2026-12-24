"""Graph for `langgraph dev`. Set WORKSHOP_REPO to the project to work on."""
from workshop.config import load_config
from workshop.orchestrator import build_orchestrator

graph = build_orchestrator(load_config()).compile()
