from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import END, START, MessagesState, StateGraph


class State(MessagesState):
    root: str
    task: str
    steps: int
    result: dict | None

@tool
def finish(success: bool, summary: str) -> str:
    """Call when done. success=false if you failed or rejected the work."""
    return "recorded"

def build_agent(get_llm, get_tools, get_system, max_steps=25):
    def begin(state):
        messages = [SystemMessage(get_system()), HumanMessage(state["task"])]
        return {"messages": messages, "steps": 0, "result": None}

    def think(state):
        llm = get_llm().bind_tools([*get_tools(state), finish])
        return {"messages": [llm.invoke(state["messages"])], "steps": state["steps"] + 1}

    def act(state):
        calls = state["messages"][-1].tool_calls
        if not calls:
            return {"messages": [HumanMessage("Use a tool, or call finish.")]}

        by_name = {t.name: t for t in [*get_tools(state), finish]}
        replies, result = [], None
        for call in calls:
            try: 
                output = by_name[call["name"]].invoke(call["args"])
                if call["name"] == "finish":
                    ok = str(call["args"]["success"]).lower() == "true"
                    result = {"success": ok, "summary": call["args"]["summary"]}

            except Exception as e:
                output = f"error: {e}"

            replies.append(ToolMessage(str(output), tool_call_id=call["id"]))

        return {"messages": replies, "result": result}

    def route(state):
        return END if state["result"] or state["steps"] >= max_steps else "think"

    # construct graph
    graph = StateGraph(State)
    graph.add_node("begin", begin)
    graph.add_node("think", think)
    graph.add_node("act", act)
    graph.add_edge(START, "begin")
    graph.add_edge("begin", "think")
    graph.add_edge("think", "act")
    graph.add_conditional_edges("act", route, ["think", END])

    return graph.compile().with_config({"recursion_limit": max_steps * 2 + 10})

def outcome(final):
    return final["result"] or {"success": False, "summary": "step limit reached"}

def run_agent(llm, tools, system, task, max_steps=25):
    graph = build_agent(lambda: llm, lambda state: tools, lambda: system, max_steps)
    return outcome(graph.invoke({"task": task, "root": ""}))