from langgraph.graph import StateGraph, START, END
from app.agents.state import AgentState
from app.agents.nodes import (
    understand_request, plan_task, retrieve_guidance,
    execute_task_tools, compose_response, safety_check,
)


def route_after_planning(state: AgentState) -> str:
    # Do not run downstream tools until the citizen has clarified an ambiguous goal.
    return "respond" if state.get("needs_clarification") else "retrieve"


def route_after_retrieval(state: AgentState) -> str:
    return "execute" if state.get("service_id") else "respond"


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("understand_request", understand_request)
    graph.add_node("plan_task", plan_task)
    graph.add_node("retrieve_guidance", retrieve_guidance)
    graph.add_node("execute_task_tools", execute_task_tools)
    graph.add_node("compose_response", compose_response)
    graph.add_node("safety_check", safety_check)

    graph.add_edge(START, "understand_request")
    graph.add_edge("understand_request", "plan_task")
    graph.add_conditional_edges(
        "plan_task",
        route_after_planning,
        {"respond": "compose_response", "retrieve": "retrieve_guidance"},
    )
    graph.add_conditional_edges(
        "retrieve_guidance",
        route_after_retrieval,
        {"execute": "execute_task_tools", "respond": "compose_response"},
    )
    graph.add_edge("execute_task_tools", "compose_response")
    graph.add_edge("compose_response", "safety_check")
    graph.add_edge("safety_check", END)
    return graph.compile()


agent_graph = build_graph()
