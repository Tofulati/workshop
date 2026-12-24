from langchain_ollama import ChatOllama


def model(cfg):
    return ChatOllama(model=cfg.model, base_url=cfg.base_url, num_ctx=cfg.context,
                      reasoning=cfg.reasoning, temperature=0)
