from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama

llm = ChatOllama(model="qwen3.5:4b", temperature=0, num_ctx=8194)
messages = [SystemMessage("You are a concise coding assistant.")]

while True:
    text = input("you> ")
    if text == "exit":
        break
    messages.append(HumanMessage(text))
    reply = llm.invoke(messages)
    messages.append(reply)
    print(reply.context, reply.usage_metadata)