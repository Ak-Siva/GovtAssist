from langgraph.graph import StateGraph, START, END
from app.agents.state import AgentState
from app.agents.nodes import understand_request, retrieve_guidance, compose_response, safety_check

def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("understand_request", understand_request)
    graph.add_node("retrieve_guidance", retrieve_guidance)
    graph.add_node("compose_response", compose_response)
    graph.add_node("safety_check", safety_check)

    graph.add_edge(START, "understand_request")
    graph.add_edge("understand_request", "retrieve_guidance")
    graph.add_edge("retrieve_guidance", "compose_response")
    graph.add_edge("compose_response", "safety_check")
    graph.add_edge("safety_check", END)
    return graph.compile()

agent_graph = build_graph()
