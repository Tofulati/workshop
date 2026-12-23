from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import START, END, MessagesState, StateGraph

class State(MessagesState):
    steps: int
    result: dict | None

@tool
def finish(success: bool, summary: str) -> str:
    """Call when done. success=false if you failed or rejected the work."""
    return "recorded"

def run_agent(llm, tools, system, task, max_steps=25):
    tools = [*tools, finish]
    by_name = {t.name: t for t in tools}
    bound = llm.bind_tools(tools)

    def think(state):
        return {"messages": [bound.invoke(state["messages"])], "steps": state["steps"] + 1}

    def act(state):
        calls = state["messages"][-1].tool_calls
        if not calls:
            return {"messages": [HumanMessage("Use a tool, or call finish.")]}
        replies, result = [], None

        for call in calls:
            print("   tool:", call["name"])
            try:
                output = by_name[call["name"]].invoke(call["args"])
                if call["name"] == "finish":
                    ok = str(call["args"]["success"]).lower() == "true"
                    result = {"sucess": ok, "summary": call["args"]["summary"]}
            except Exception as e:
                output = f"error: {e}"
            replies.append(ToolMessage(str(output), tool_call_id=call["id"]))

        return {"messages": replies, "result": result}

    def route(state):
        return END if state["result"] or state["steps"] >= max_steps else "think"

    # Graph Construction
    graph = StateGraph(State)
    graph.add_node("think", think)
    graph.add_node("act", act)
    graph.add_edge(START, "think")
    graph.add_edge("think", "act")
    graph.add_conditional_edges("act", route, ["think", END])

    start = {"messages": [SystemMessage(system), HumanMessage(task)], "steps": 0, "result": None}
    final = graph.compile().invoke(start, {"recursion_limit": max_steps * 2 + 5})

    return final["result"] or {"success": False, "summary": "step limit reached"}