import os

from langchain_ollama import ChatOllama

def model():
    name = os.getenv("OLLAMA_MODEL", "qwen3.5:4b")
    return ChatOllama(model = name, temperature=0, num_ctx=8192, reasoning=False)