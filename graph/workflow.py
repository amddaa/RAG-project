"""
LangGraph Workflow - Human-in-the-Loop Grant Proposal System

This workflow implements a StateGraph with interrupt pattern for human interaction.
The graph pauses when awaiting_human_input=True and resumes after user provides input.
"""
from langgraph.graph import StateGraph, END
from state.grant_state import GrantProposalState

from agents.template_architect import template_architect_node
from agents.requirements_analyst import requirements_analyst_node, human_interaction_node
from agents.knowledge_scout import knowledge_scout_node
from agents.writer import writer_node
from agents.critic import critic_node
from agents.publisher import publisher_node


def route_after_analyst(state: GrantProposalState) -> str:
    """
    Conditional routing after RequirementsAnalyst.
    If awaiting_human_input=True -> human_interaction
    Otherwise -> knowledge_scout
    """
    if state.get("awaiting_human_input", False):
        return "human_interaction"
    return "knowledge_scout"


def route_after_human(state: GrantProposalState) -> str:
    """
    After human provides input, go back to analyst to validate.
    """
    return "requirements_analyst"


def route_after_critic(state: GrantProposalState) -> str:
    """
    Conditional routing after Critic.
    If score >= 0.9 -> publisher
    Otherwise -> writer (for revision)
    """
    score = state.get("verification_score", 0.0)
    if score >= 0.9:
        return "publisher"
    return "writer"


def create_grant_graph(entry_point: str = "template_architect"):
    """
    Create the LangGraph StateGraph with Human-in-the-Loop pattern.
    
    Args:
        entry_point: Which node to start from. Use "template_architect" for new runs,
                     or "requirements_analyst" when resuming after user input.
    
    Flow:
    1. template_architect -> requirements_analyst
    2. requirements_analyst -> [human_interaction | knowledge_scout]
    3. human_interaction -> requirements_analyst (loop until complete)
    4. knowledge_scout -> writer
    5. writer -> critic
    6. critic -> [publisher | writer] (loop until quality threshold)
    7. publisher -> END
    """
    builder = StateGraph(GrantProposalState)
    
    # Add all nodes
    builder.add_node("template_architect", template_architect_node)
    builder.add_node("requirements_analyst", requirements_analyst_node)
    builder.add_node("human_interaction", human_interaction_node)
    builder.add_node("knowledge_scout", knowledge_scout_node)
    builder.add_node("writer", writer_node)
    builder.add_node("critic", critic_node)
    builder.add_node("publisher", publisher_node)
    
    # Set entry point (can start from different nodes when resuming)
    builder.set_entry_point(entry_point)
    
    # Only add edge from template_architect if starting from there
    if entry_point == "template_architect":
        builder.add_edge("template_architect", "requirements_analyst")
    
    # Conditional edge: requirements_analyst -> [human_interaction | knowledge_scout]
    builder.add_conditional_edges(
        "requirements_analyst",
        route_after_analyst,
        {
            "human_interaction": "human_interaction",
            "knowledge_scout": "knowledge_scout"
        }
    )
    
    # Edge: human_interaction -> requirements_analyst (loop back to validate)
    builder.add_edge("human_interaction", "requirements_analyst")
    
    # Linear edges: knowledge_scout -> writer -> critic
    builder.add_edge("knowledge_scout", "writer")
    builder.add_edge("writer", "critic")
    
    # Conditional edge: critic -> [publisher | writer]
    builder.add_conditional_edges(
        "critic",
        route_after_critic,
        {
            "publisher": "publisher",
            "writer": "writer"
        }
    )
    
    # Final edge: publisher -> END
    builder.add_edge("publisher", END)
    
    # Compile WITHOUT interrupt - we handle pausing manually in app.py
    graph = builder.compile()
    
    return graph


def create_graph_without_interrupt():
    """
    Create graph WITHOUT interrupt (for testing or automated runs).
    """
    builder = StateGraph(GrantProposalState)
    
    builder.add_node("template_architect", template_architect_node)
    builder.add_node("requirements_analyst", requirements_analyst_node)
    builder.add_node("human_interaction", human_interaction_node)
    builder.add_node("knowledge_scout", knowledge_scout_node)
    builder.add_node("writer", writer_node)
    builder.add_node("critic", critic_node)
    builder.add_node("publisher", publisher_node)
    
    builder.set_entry_point("template_architect")
    builder.add_edge("template_architect", "requirements_analyst")
    
    builder.add_conditional_edges(
        "requirements_analyst",
        route_after_analyst,
        {
            "human_interaction": "human_interaction",
            "knowledge_scout": "knowledge_scout"
        }
    )
    
    builder.add_edge("human_interaction", "requirements_analyst")
    builder.add_edge("knowledge_scout", "writer")
    builder.add_edge("writer", "critic")
    
    builder.add_conditional_edges(
        "critic",
        route_after_critic,
        {
            "publisher": "publisher",
            "writer": "writer"
        }
    )
    
    builder.add_edge("publisher", END)
    
    # Compile WITHOUT interrupt
    return builder.compile()


__all__ = ["create_grant_graph", "create_graph_without_interrupt"]
