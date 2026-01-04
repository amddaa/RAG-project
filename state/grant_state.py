"""State management for the Grant Proposal Multi-Agent System."""
from typing import TypedDict, List, Dict, Optional, Annotated
from langchain_core.messages import BaseMessage
import operator


class GrantProposalState(TypedDict):
    """
    Global state for the GrantForge graph with Human-in-the-Loop support.
    """
    # Human-in-the-Loop fields
    pending_question: Optional[str]  # Question to ask user
    awaiting_human_input: bool  # Flag for interrupt state
    collected_info: Dict[str, str]  # {"pi_name": "", "institution": "", "topic": "", "goals": ""}
    
    # User interaction
    user_dialogue_history: Annotated[List[BaseMessage], operator.add]
    user_input: str  # The user's project context/description
    
    # Template and content
    selected_template_schema: Optional[Dict]
    draft_content: Dict[str, str]
    
    # RAG evidence
    retrieved_evidence: List[Dict]  # List of retrieved documents/snippets
    
    # Verification
    verification_score: Optional[float]
    critique_notes: Annotated[List[str], operator.add]
    sections_to_revise: Optional[List[str]]  # Targeted sections for revision
    revision_count: int  # Track revisions to prevent infinite loops
    
    # Output
    final_pdf_path: Optional[str]
    custom_pdf_text: Optional[str]
    activity_log: Optional[List[str]]  # Detailed logs from the latest agent execution


def create_initial_state(user_input: str = "", custom_pdf_text: Optional[str] = None) -> GrantProposalState:
    """Create a new initial state with all required fields."""
    return {
        "pending_question": None,
        "awaiting_human_input": False,
        "collected_info": {
            "pi_name": "",
            "institution": "",
            "topic": "",
            "goals": ""
        },
        "user_dialogue_history": [],
        "user_input": user_input,
        "selected_template_schema": None,
        "draft_content": {},
        "retrieved_evidence": [],
        "verification_score": 0.0,
        "critique_notes": [],
        "sections_to_revise": [],
        "revision_count": 0,
        "final_pdf_path": None,
        "custom_pdf_text": custom_pdf_text,
        "activity_log": []
    }


__all__ = ["GrantProposalState", "create_initial_state"]
