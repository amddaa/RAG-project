"""
Writer Agent - "The Silent Professional"

This agent outputs ONLY grant content. ZERO conversational filler.
Output is treated as direct input to a PDF compiler.
"""
from typing import Dict, Any, List
from state.grant_state import GrantProposalState
from rag.llm import generate
from utils.progress import push_progress
import re
import time


def format_evidence(field: str, evidence: List[Dict]) -> str:
    """Format retrieved evidence for a specific field."""
    relevant_docs = [doc['text'] for doc in evidence if doc.get('for_field') == field]
    if not relevant_docs:
        return "No specific examples found in knowledge base."
    return "\n\n---\n\n".join(relevant_docs[:3])


def build_context_from_collected_info(collected_info: Dict[str, str], user_input: str) -> str:
    """Build a structured context string from collected information."""
    parts = []
    
    if collected_info.get("pi_name"):
        parts.append(f"Principal Investigator: {collected_info['pi_name']}")
    if collected_info.get("institution"):
        parts.append(f"Institution: {collected_info['institution']}")
    if collected_info.get("topic"):
        parts.append(f"Research Topic: {collected_info['topic']}")
    if collected_info.get("goals"):
        parts.append(f"Project Goals: {collected_info['goals']}")
    
    context = "\n".join(parts)
    
    if user_input:
        context += f"\n\nAdditional Context:\n{user_input}"
    
    return context


def build_preview_markdown(drafts: Dict[str, str], title: str = "Grant Proposal") -> str:
    """Build markdown preview from drafts."""
    if not drafts:
        return ""
    markdown = f"# {title}\n\n"
    for section, content in drafts.items():
        markdown += f"## {section}\n\n{content}\n\n---\n\n"
    return markdown


# Forbidden patterns that indicate conversational filler
FILLER_PATTERNS = [
    r"^(Certainly|Here is|Sure|Of course|I'd be happy|I can help)",
    r"^I (can|will|am able to|have) (generate|provide|draft|write|create)",
    r"^(Let me|Allow me|I'll)",
    r"```",  # Markdown code blocks
    r"^Note:|^Explanation:|^P\.S\.:",
    r"^---\s*$",  # Horizontal rules at start
]


def strip_filler(text: str) -> str:
    """Remove any conversational filler from the start of text."""
    lines = text.split('\n')
    cleaned_lines = []
    started_content = False
    
    for line in lines:
        # Skip empty lines at the start
        if not started_content and not line.strip():
            continue
        
        # Check for filler patterns
        is_filler = False
        for pattern in FILLER_PATTERNS:
            if re.search(pattern, line.strip(), re.IGNORECASE):
                is_filler = True
                break
        
        if is_filler and not started_content:
            continue  # Skip filler at the start
        
        started_content = True
        cleaned_lines.append(line)
    
    return '\n'.join(cleaned_lines).strip()


def writer_node(state: GrantProposalState) -> Dict[str, Any]:
    """
    Node: The Writer ("Silent Professional")
    
    Drafts ALL grant sections. Output is ONLY the grant content.
    NO conversational filler. NO meta-commentary.
    """
    schema = state.get("selected_template_schema", {})
    evidence = state.get("retrieved_evidence", [])
    draft_content = state.get("draft_content", {})
    collected_info = state.get("collected_info", {})
    user_input = state.get("user_input", "")
    critique_notes = state.get("critique_notes", [])
    revision_count = state.get("revision_count", 0)
    
    header_msg = f"--- Writer: Drafting Proposal (Revision #{revision_count}) ---"
    print(header_msg)
    push_progress(f"✍️ **Writer** (Revision #{revision_count})\n\n{header_msg}", "writer")
    
    logs = [header_msg]
    
    # Build context from collected information
    full_context = build_context_from_collected_info(collected_info, user_input)
    
    new_drafts = {}
    is_revision = len(critique_notes) > 0
    sections_to_revise = state.get("sections_to_revise", [])
    
    # If explicitly revising specific sections, log this
    if is_revision and sections_to_revise:
        print(f"Writer: Targeted revision for sections: {sections_to_revise}")
        logs.append(f"Targeted revision for: {sections_to_revise}")
    
    for field, desc in schema.items():
        # LOGIC: Skip regeneration if:
        # 1. Content exists AND
        # 2. (Not in revision mode) OR (In revision mode BUT this section is NOT triggered for revision)
        #
        # A section is triggered for revision if:
        # - sections_to_revise is EMPTY (implies global revision needed)
        # - field is IN sections_to_revise
        
        needs_revision = False
        if is_revision:
            if not sections_to_revise:
                needs_revision = True  # specific list empty -> revise all
            elif field in sections_to_revise:
                needs_revision = True  # field explicitly listed
        
        if draft_content.get(field) and not needs_revision:
            new_drafts[field] = draft_content[field]
            continue
        
        writing_msg = f"Writing section: {field}..."
        print(writing_msg)
        logs.append(writing_msg)
        push_progress(f"✍️ {writing_msg}", "writer")
        start_time = time.time()
        
        # Get relevant evidence
        context_evidence = format_evidence(field, evidence)
        
        # Build critique context if revising
        critique_context = ""
        if is_revision and critique_notes:
            latest = critique_notes[-1]
            critique_context = f"""
<REVISION_REQUIRED>
The previous draft was REJECTED. You MUST fix the following issues:
{latest}
</REVISION_REQUIRED>
"""
        
        # THE SILENT PROFESSIONAL PROMPT
        prompt = f"""<SYSTEM_DIRECTIVE>
You are a PDF compiler input stream. Your output is piped DIRECTLY into a document generator.
ANY text that is not the grant proposal content will cause a COMPILATION ERROR.

FORBIDDEN PATTERNS (will cause immediate termination):
- "Certainly", "Here is", "I have written", "Sure", "Of course", "I'd be happy"
- Markdown code block wrappers (``` or ```)
- "Note:", "Explanation:", "P.S.:", "Let me"
- Any meta-commentary about the text
- Empty pleasantries or acknowledgments

OUTPUT FORMAT:
- Write in Clean, Professional, Academic Prose (PDF-Ready).
- Structure your response using clear paragraphs.
- Use **bold** ONLY for critical emphasis (it will be rendered stylistically).
- Do NOT use complex markdown (tables, blockquotes).
- Write as the Principal Investigator.
- Use specific details from the context provided.
- Use [PLACEHOLDER] for any missing specific details.
- NO introductory sentences - start directly with content.
- DO NOT repeat the Section Name or Title as a header (it is auto-generated). START DIRECTLY WITH BODY TEXT.

OUTPUT ONLY THE SECTION CONTENT. NOTHING ELSE.
</SYSTEM_DIRECTIVE>

<SECTION_TO_WRITE>
Section Name: {field}
Requirements: {desc}
</SECTION_TO_WRITE>

<PROJECT_CONTEXT>
{full_context}
</PROJECT_CONTEXT>

<REFERENCE_MATERIAL>
{context_evidence}
</REFERENCE_MATERIAL>
{critique_context}
BEGIN WRITING THE '{field}' SECTION NOW. OUTPUT ONLY THE CONTENT:"""

        # Configure options based on field type
        options = {"temperature": 0.3}
        if field == "Project Title":
            options["num_predict"] = 128
        else:
            options["num_predict"] = 3000  # Substantial content
        
        try:
            response = generate(prompt, options=options, stream=False)
            
            # Post-processing: Strip any remaining filler
            cleaned_response = strip_filler(response)
            
            # Additional cleanup
            cleaned_response = cleaned_response.replace("```", "").strip()
            
            # Fallback if empty
            if not cleaned_response:
                cleaned_response = f"[Content generation failed for {field}. Please regenerate.]"
            
            new_drafts[field] = cleaned_response
            
            duration = time.time() - start_time
            completed_msg = f"  Completed '{field}' in {duration:.2f}s ({len(cleaned_response)} chars)"
            print(completed_msg)
            logs.append(completed_msg)
            
            # Push progress update with preview
            title = collected_info.get("topic", "Grant Proposal")
            preview_md = build_preview_markdown(new_drafts, title)
            push_progress(f"✅ {completed_msg}", "writer", preview_md)
            
        except Exception as e:
            error_msg = f"  ERROR drafting '{field}': {e}"
            print(error_msg)
            logs.append(error_msg)
            push_progress(f"❌ {error_msg}", "writer")
            new_drafts[field] = f"[Error generating section: {e}]"
    
    return {
        "draft_content": new_drafts,
        "revision_count": revision_count + 1,
        "activity_log": logs
    }


__all__ = ["writer_node"]
