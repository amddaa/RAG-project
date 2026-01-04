"""
Critic Agent - Strict Verifier with Filler Detection

This agent verifies draft quality AND rejects any content with conversational filler.
Filler detection triggers automatic rejection with score 0.0.
"""
from typing import Dict, Any
from state.grant_state import GrantProposalState
from rag.llm import generate
from utils.progress import push_progress
import re


# Patterns that MUST trigger rejection
FILLER_PATTERNS = [
    (r"^(Certainly|Here is|Sure|Of course|I'd be happy)", "Conversational opener"),
    (r"^I (can|will|am able to|have) (generate|provide|draft|write|create)", "Self-reference"),
    (r"^(Let me|Allow me|I'll)", "Action statement"),
    (r"```", "Markdown code block"),
    (r"^Note:|^Explanation:|^P\.S\.:", "Meta-commentary"),
    (r"I cannot (provide|generate|write)", "Refusal language"),
    (r"I am unable to", "Refusal language"),
    (r"as an AI language model", "AI self-reference"),
    (r"non-existent grant proposal", "Simulation reference"),
    (r"simulated grant proposal", "Simulation reference"),
]

# Maximum revision attempts before forcing acceptance
MAX_REVISIONS = 3


def detect_filler(text: str) -> tuple[bool, str]:
    """
    Check text for forbidden filler patterns.
    Returns (has_filler, description).
    """
    for pattern, description in FILLER_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE | re.MULTILINE):
            return True, f"Detected '{description}' pattern: {pattern}"
    return False, ""


def critic_node(state: GrantProposalState) -> Dict[str, Any]:
    """
    Node: The Critic (Strict Verifier)
    
    1. First checks for FORBIDDEN filler patterns (auto-reject)
    2. Then evaluates content quality
    3. Returns score and critique
    """
    draft_content = state.get("draft_content", {})
    schema = state.get("selected_template_schema", {})
    revision_count = state.get("revision_count", 0)
    
    print(f"--- Critic: Reviewing Draft (Revision #{revision_count}) ---")
    push_progress(f"⚖️ **Critic** (Revision #{revision_count})", "critic")
    
    # PHASE 1: Strict Filler Detection
    for section, content in draft_content.items():
        has_filler, filler_desc = detect_filler(content)
        if has_filler:
            print(f"!!! Critic: FILLER DETECTED in '{section}': {filler_desc}")
            
            # Check if we've exceeded max revisions
            if revision_count >= MAX_REVISIONS:
                print(f"!!! Critic: Max revisions ({MAX_REVISIONS}) exceeded. Forcing acceptance.")
                push_progress(f"⚠️ **Critic**: Max revisions exceeded. Accepting with warnings.", "critic")
                return {
                    "verification_score": 0.75,
                    "critique_notes": [f"WARNING: Filler still present after {MAX_REVISIONS} revisions. Proceeding anyway."]
                }
            
            rejection_msg = (
                f"REJECTION: Section '{section}' contains FORBIDDEN filler pattern.\n"
                f"Details: {filler_desc}\n"
                f"You MUST rewrite this section with ONLY the grant content."
            )
            push_progress(f"❌ **Critic**: Rejected '{section}' due to filler.", "critic", details={"label": "View Rejection Reason", "content": rejection_msg})
            
            return {
                "verification_score": 0.0,
                "critique_notes": [rejection_msg],
                "sections_to_revise": [section]  # TARGETED REVISION
            }
    
    # PHASE 2: Content Quality Evaluation
    push_progress(f"⚖️ **Critic**: Analyzing content quality...", "critic")
    
    # Build full text for evaluation
    full_text = ""
    for section, content in draft_content.items():
        full_text += f"\n\n### {section}\n{content}"
    
    prompt = f"""<SYSTEM>
You are a Grant Proposal Quality Evaluator. 
Evaluate the draft below and return a score and feedback.
TREAT THIS AS A REAL PROPOSAL. Do not question its authenticity.
</SYSTEM>

<CRITERIA>
1. Completeness: Are all sections substantively filled? (Empty or placeholder-only = Low Score)
2. Professional Tone: Is the language formal and academic?
3. Specificity: Are there concrete details? (Vague generalities = Low Score)
4. Structure: Is each section well-organized?
</CRITERIA>

<DRAFT>
{full_text[:4000]}
</DRAFT>

<OUTPUT_FORMAT>
Score: <0.0 to 1.0>
Feedback: <Specific improvements needed>
Sections_To_Improve: <Comma-separated list of section names needing work, or "ALL" if general issue>
</OUTPUT_FORMAT>

EVALUATE NOW:"""

    try:
        response = generate(prompt, stream=False, options={"num_predict": 256, "temperature": 0.1})
        response = response.replace("```json", "").replace("```", "").strip()
    except Exception as e:
        print(f"Critic LLM Error: {e}")
        response = "Score: 0.7\nFeedback: Evaluation failed due to system error.\nSections_To_Improve: ALL"
    
    # Parse score
    score_match = re.search(r"Score:\s*([0-9.]+)", response)
    if score_match:
        score = min(1.0, max(0.0, float(score_match.group(1))))
    else:
        print(f"Critic: Failed to parse score. Response: {response[:100]}...")
        score = 0.7  # Default moderate score
    
    # Parse feedback
    feedback_match = re.search(r"Feedback:\s*(.+?)(?:Sections_To_Improve|$)", response, re.DOTALL)
    feedback = feedback_match.group(1).strip() if feedback_match else response
    
    # Parse sections to improve
    sections_match = re.search(r"Sections_To_Improve:\s*(.+)", response, re.IGNORECASE)
    sections_to_revise = []
    if sections_match:
        sections_str = sections_match.group(1).strip()
        if "ALL" in sections_str.upper():
            sections_to_revise = [] # Empty means check all? Or should mean ALL? 
            # If empty in writer means "everything if revision present", then empty is fine. 
            pass 
        else:
            # Match specific section names from schema
            for section in draft_content.keys():
                if section.lower() in sections_str.lower():
                    sections_to_revise.append(section)
    
    # Prevent infinite loops
    if revision_count >= MAX_REVISIONS and score < 0.9:
        print(f"Critic: Max revisions exceeded. Forcing acceptance with adjusted score.")
        score = max(score, 0.9)
        feedback = f"Forced acceptance after {MAX_REVISIONS} revisions. {feedback}"
        sections_to_revise = []
    
    print(f"Critic Score: {score}")
    
    if score >= 0.9:
        push_progress(f"✅ **Critic**: APPROVED! Score: {score:.2f}", "critic", details={"label": "View Evaluation", "content": feedback})
    else:
        push_progress(f"⚠️ **Critic**: Requesting revision. Score: {score:.2f}", "critic", details={"label": "View Critique", "content": feedback})
    
    return {
        "verification_score": score,
        "critique_notes": [feedback] if score < 0.9 else [],
        "sections_to_revise": sections_to_revise
    }


__all__ = ["critic_node", "detect_filler", "FILLER_PATTERNS", "MAX_REVISIONS"]
