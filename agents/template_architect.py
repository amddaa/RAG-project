from typing import Dict, Any
from state.grant_state import GrantProposalState
from langchain_core.messages import SystemMessage, HumanMessage

from rag.llm import generate
import json
import re

def analyze_custom_template(text_content: str) -> dict:
    """
    Uses LLM to analyze a document structure and extract a grant schema.
    """
    print("--- Architect: Analyzing Custom PDF Template ---")
    prompt = f"""
    You are a Data Scraper. Extract the structure of this grant proposal.
    
    TASK: Return a JSON object where keys are the SECTION HEADERS found in the text, and values are brief descriptions.
    
    TEXT:
    {text_content[:3000]}
    
    REQUIRED OUTPUT FORMAT:
    {{
      "Section Name": "Description",
      "Another Section": "Description"
    }}
    
    RULES:
    1. Output ONLY valid JSON.
    2. No markdown formatting (no ```json blocks).
    3. No intro text.
    4. Capture top-level headers only.
    """
    
    try:
        response = generate(prompt, stream=False)
        print(f"DEBUG: Architect Raw Response: {response[:200]}...") # Debug log
        
        # Clean markdown code blocks if present
        clean_response = response.replace("```json", "").replace("```", "").strip()
        
        # Attempt to find JSON in response with a more tolerant regex
        match = re.search(r"\{[\s\S]*\}", clean_response)
        if match:
            json_str = match.group(0)
            return json.loads(json_str)
        else:
            print("Architect: Failed to find JSON in analysis. Using fallback.")
            return {}
    except Exception as e:
        print(f"Architect Analysis Error: {e}")
        return {}

def template_architect_node(state: GrantProposalState) -> dict:
    """
    node A: Selects or Generates the proposal structure.
    """
    custom_text = state.get("custom_pdf_text")
    
    if custom_text:
        # Dynamic Mode
        schema = analyze_custom_template(custom_text)
        if not schema:
             # Fallback if analysis fails
             print("Architect: Fallback to default template due to error.")
             schema = _get_default_schema()
    else:
        # Default Mode
        print("--- Architect: Assigning Default Template ---")
        schema = _get_default_schema()

    return {"selected_template_schema": schema}

def _get_default_schema():
    return {
        "Project Title": "A descriptive title for the project.",
        "Executive Summary": "High-level overview of the problem, solution, and impact.",
        "Problem Statement": "Detailed description of the issue being addressed.",
        "Methodology": "Technical approach, agent architecture, and implementation plan.",
        "Impact": "Expected outcomes, metrics (KPIs), and benefits.",
        "Budget": "Estimated costs for infrastructure, personnel, and resources."
    }
