"""
Requirements Analyst Agent - "The Interrogator"

This agent validates that all required information is present before proceeding.
It NEVER guesses or hallucinates details. If ANY required field is missing,
it routes to HumanInteraction with a specific question.
"""
from typing import Dict, Any, Optional
from state.grant_state import GrantProposalState
from rag.llm import generate
import json
import re


REQUIRED_FIELDS = {
    "pi_name": {
        "question": "Who is the Principal Investigator (lead researcher) for this grant?",
        "extraction_prompt": "Extract the PI name or lead researcher name"
    },
    "institution": {
        "question": "Which institution or organization is applying for this grant?",
        "extraction_prompt": "Extract the institution or organization name"
    },
    "topic": {
        "question": "What is the specific research topic or field? (e.g., 'Machine Learning for Drug Discovery', not just 'Biology')",
        "extraction_prompt": "Extract the specific research topic or field"
    },
    "goals": {
        "question": "What are the specific goals or deliverables for this project?",
        "extraction_prompt": "Extract the specific project goals or deliverables"
    }
}


def extract_info_from_input(user_input: str) -> Dict[str, str]:
    """
    Use LLM to extract structured information from user input.
    Returns dict with extracted fields (empty string if not found).
    """
    prompt = f"""<SYSTEM>
You are an information extraction system for grant proposals. 
Your job is to carefully read the user's input and extract key information.
Be thorough - look for any mention of names, institutions, topics, or goals.
If information can be reasonably inferred from context, extract it.
Only return empty string if the field is truly not mentioned at all.
</SYSTEM>

<INPUT>
{user_input}
</INPUT>

<INSTRUCTIONS>
Extract these fields from the input above:

1. pi_name: The Principal Investigator, lead researcher, PI, or any person name mentioned as leading the project
   - Look for patterns like "PI:", "Principal Investigator:", or just a person's name with title (Dr., Prof., etc.)
   
2. institution: The university, organization, company, or institution
   - Look for patterns like "at [Institution]", "Institution:", or university/company names
   
3. topic: The research topic, field, subject, or what the grant is about
   - Look for what the proposal is FOR, the technology, science, or field being studied
   
4. goals: The objectives, deliverables, outcomes, or what they want to achieve
   - Look for lists of goals, expected outcomes, or purpose statements

Return ONLY valid JSON. Use empty string "" only if that field is truly absent:
{{"pi_name": "extracted or empty", "institution": "extracted or empty", "topic": "extracted or empty", "goals": "extracted or empty"}}
</INSTRUCTIONS>

JSON OUTPUT:"""

    try:
        response = generate(prompt, stream=False, options={"num_predict": 512, "temperature": 0.1})
        # Clean and parse JSON
        cleaned = response.replace("```json", "").replace("```", "").strip()
        match = re.search(r"\{[\s\S]*\}", cleaned)
        if match:
            extracted = json.loads(match.group(0))
            print(f"Requirements Analyst: Raw extraction: {extracted}")
            return {
                "pi_name": str(extracted.get("pi_name", "")).strip(),
                "institution": str(extracted.get("institution", "")).strip(),
                "topic": str(extracted.get("topic", "")).strip(),
                "goals": str(extracted.get("goals", "")).strip()
            }
    except Exception as e:
        print(f"Requirements Analyst: Extraction error: {e}")
    
    return {"pi_name": "", "institution": "", "topic": "", "goals": ""}


def requirements_analyst_node(state: GrantProposalState) -> Dict[str, Any]:
    """
    Node: The Requirements Analyst ("Interrogator")
    
    Validates that all required information is present.
    Routes to HumanInteraction if ANY field is missing.
    NEVER proceeds with incomplete information.
    """
    print("--- Requirements Analyst: Validating Information ---")
    
    # Get current collected info
    collected_info = state.get("collected_info", {
        "pi_name": "",
        "institution": "",
        "topic": "",
        "goals": ""
    })
    
    # On first run, try to extract info from user_input
    user_input = state.get("user_input", "")
    if user_input and not any(collected_info.values()):
        print("Requirements Analyst: Extracting information from initial input...")
        extracted = extract_info_from_input(user_input)
        collected_info = {
            "pi_name": extracted.get("pi_name", "") or collected_info.get("pi_name", ""),
            "institution": extracted.get("institution", "") or collected_info.get("institution", ""),
            "topic": extracted.get("topic", "") or collected_info.get("topic", ""),
            "goals": extracted.get("goals", "") or collected_info.get("goals", "")
        }
        print(f"Requirements Analyst: Extracted info: {collected_info}")
    
    # Check for missing required fields
    missing_fields = []
    for field_key in REQUIRED_FIELDS.keys():
        if not collected_info.get(field_key):
            missing_fields.append(field_key)
    
    if missing_fields:
        # Get the first missing field and its question
        first_missing = missing_fields[0]
        question = REQUIRED_FIELDS[first_missing]["question"]
        
        print(f"Requirements Analyst: Missing field '{first_missing}'. Asking user.")
        
        return {
            "collected_info": collected_info,
            "pending_question": question,
            "awaiting_human_input": True
        }
    
    # All fields present - proceed to next stage
    print("Requirements Analyst: All required information collected. Proceeding.")
    
    return {
        "collected_info": collected_info,
        "pending_question": None,
        "awaiting_human_input": False
    }


def human_interaction_node(state: GrantProposalState) -> Dict[str, Any]:
    """
    Node: Human Interaction
    
    This is a "pause" node that signals the UI to collect user input.
    The actual input collection happens in the Streamlit app.
    When resumed, the user's response should be in user_dialogue_history.
    """
    print("--- Human Interaction: Waiting for user response ---")
    
    # The interrupt happens here - the graph will pause
    # and the UI will collect the user's response
    
    # Get the latest user message (added by UI after interrupt)
    dialogue_history = state.get("user_dialogue_history", [])
    collected_info = state.get("collected_info", {})
    pending_question = state.get("pending_question", "")
    
    # Determine which field the question was for
    field_to_update = None
    for field_key, field_config in REQUIRED_FIELDS.items():
        if field_config["question"] == pending_question:
            field_to_update = field_key
            break
    
    # If there's a new user message, extract the answer
    if dialogue_history:
        last_message = dialogue_history[-1]
        if hasattr(last_message, 'content'):
            user_response = last_message.content
        else:
            user_response = str(last_message)
        
        if field_to_update and user_response:
            collected_info[field_to_update] = user_response.strip()
            print(f"Human Interaction: Updated '{field_to_update}' = '{user_response.strip()}'")
    
    return {
        "collected_info": collected_info,
        "awaiting_human_input": False,
        "pending_question": None
    }


__all__ = ["requirements_analyst_node", "human_interaction_node", "REQUIRED_FIELDS"]
