import os
from typing import Dict, Any
from state.grant_state import GrantProposalState
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

def publisher_node(state: GrantProposalState) -> Dict[str, Any]:
    """
    Node F: The Publisher.
    Compiles the text into a professional PDF.
    """
    draft_content = state.get("draft_content", {})
    filename = "grant_proposal.pdf"
    filepath = os.path.abspath(filename)
    
    print(f"--- Publisher: Generating PDF at {filepath} ---")
    
    doc = SimpleDocTemplate(filepath, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    title = state.get("selected_template_schema", {}).get("Project Title", "Grant Proposal")
    story.append(Paragraph(f"Grant Proposal: {title}", styles['Title']))
    story.append(Spacer(1, 12))
    
    for section, content in draft_content.items():
        story.append(Paragraph(section, styles['Heading2']))
        # Split by newlines to avoid massive blocks
        for paragraph in content.split('\n'):
            if paragraph.strip():
                story.append(Paragraph(paragraph.strip(), styles['BodyText']))
                story.append(Spacer(1, 6))
        story.append(Spacer(1, 12))
        
    try:
        doc.build(story)
    except Exception as e:
        print(f"PDF Generation Failed: {e}")
        return {"final_pdf_path": None}
        
    return {"final_pdf_path": filepath}
