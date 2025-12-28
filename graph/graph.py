from __future__ import annotations

from typing import Any, Dict

from langgraph.graph import END, StateGraph

from graph.nodes.intake_clarifier import intake_clarifier
from graph.nodes.judge import judge
from graph.nodes.rag_retriever import rag_retriever
from graph.nodes.renderer import renderer
from graph.nodes.template_selector import template_selector
from graph.nodes.writer import writer
from graph.state import GrantState


MAX_ITERATIONS = 2


def _needs_revision(state: Dict[str, Any]) -> str:
    if state.get("needs_revision") and state.get("iteration", 0) < MAX_ITERATIONS:
        return "revise"
    return "finalize"


def build_graph() -> StateGraph:
    graph = StateGraph(GrantState)
    graph.add_node("template_selector", template_selector)
    graph.add_node("intake_clarifier", intake_clarifier)
    graph.add_node("rag_retriever", rag_retriever)
    graph.add_node("writer", writer)
    graph.add_node("judge", judge)
    graph.add_node("renderer", renderer)

    graph.set_entry_point("template_selector")
    graph.add_edge("template_selector", "intake_clarifier")
    graph.add_conditional_edges(
        "intake_clarifier",
        lambda state: "ready" if state.get("ready") else "needs_input",
        {
            "ready": "rag_retriever",
            "needs_input": END,
        },
    )
    graph.add_edge("rag_retriever", "writer")
    graph.add_edge("writer", "judge")
    graph.add_conditional_edges(
        "judge",
        _needs_revision,
        {
            "revise": "writer",
            "finalize": "renderer",
        },
    )
    graph.add_edge("renderer", END)

    return graph


def run_graph(state: Dict[str, Any]) -> Dict[str, Any]:
    graph = build_graph()
    compiled = graph.compile()
    return compiled.invoke(state)
