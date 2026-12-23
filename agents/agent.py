from langchain_core.messages import HumanMessage, ToolMessage
from langchain_ollama import ChatOllama
from tools import make_tools
from pathlib import Path

llm = ChatOllama(model="qwen3.5:4b", temperature=0, num_ctx=8194)
tools = make_tools(Path(__file__).resolve().parent.parent / "playground")
by_name = {t.name: t for t in tools}
bound = llm.bind_tools(tools)

messages = [HumanMessage(input("task> "))]
for step in range(10):
    reply = bound.invoke(messages)
    messages.append(reply)

    if not reply.tool_calls:
        print(reply.content)
        break

    for call in reply.tool_calls:
        print("tool:", call["name"], call["args"])
        try:
            result = by_name[call["name"]].invoke(call["args"])
        except Exception as e:
            result = f"error: {e}"

        # Print debug if necessary
        # print(" [Debug]", str(result)[:300])

        messages.append(ToolMessage(str(result), tool_call_id=call["id"]))