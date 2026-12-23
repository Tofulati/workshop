from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama

import os
from dotenv import load_dotenv

load_dotenv()

llm = ChatOllama(model=os.getenv("OLLAMA_MODEL"), temperature=0, num_ctx=8194)
messages = [SystemMessage("You are a concise coding assistant.")]

while True:
    text = input("you> ")
    if text == "exit":
        break
    messages.append(HumanMessage(text))
    reply = llm.invoke(messages)
    messages.append(reply)
    print(reply.content, reply.usage_metadata)