from io import BytesIO
import re
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT

def convert_markdown_to_pdf_bytes(markdown_text: str) -> bytes:
    """
    Convert a simple Markdown string to PDF bytes.
    Supports # Title, ## Section, and paragraphs.
    Converts **bold** to <b>bold</b>.
    """
    buffer = BytesIO()
    # Add margins for professional look
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=72)
    styles = getSampleStyleSheet()
    
    # Custom styles
    # Justified body text with spacing
    styles.add(ParagraphStyle(name='CustomBody', parent=styles['Normal'], alignment=TA_JUSTIFY, leading=14, spaceAfter=8, fontSize=11))
    # Elegant Headers
    styles.add(ParagraphStyle(name='CustomTitle', parent=styles['Title'], spaceAfter=24, fontSize=24, leading=28))
    styles.add(ParagraphStyle(name='CustomH2', parent=styles['Heading2'], spaceAfter=12, fontSize=16, leading=20, textColor='black'))
    styles.add(ParagraphStyle(name='CustomH3', parent=styles['Heading3'], spaceAfter=8, fontSize=13, leading=16, textColor='#333333'))

    story = []
    
    lines = markdown_text.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # Basic Markdown -> XML conversion for ReportLab
        # Bold
        line = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', line)
        # Italic
        line = re.sub(r'\*(.*?)\*', r'<i>\1</i>', line)
        
        if line.startswith("# "):
            # Title
            text = line[2:].strip()
            story.append(Paragraph(text, styles['CustomTitle']))
            story.append(Spacer(1, 12))
        elif line.startswith("## "):
            # Section Header
            text = line[3:].strip()
            story.append(Paragraph(text, styles['CustomH2']))
            story.append(Spacer(1, 6))
        elif line.startswith("### "):
             # Sub-Section Header
            text = line[4:].strip()
            story.append(Paragraph(text, styles['CustomH3']))
            story.append(Spacer(1, 6))
        elif line.startswith("---") or line.startswith("***"):
             story.append(Spacer(1, 12))
        elif line.startswith("- ") or line.startswith("* "):
             # List item (simple)
             text = "• " + line[2:].strip()
             story.append(Paragraph(text, styles['CustomBody']))
        else:
            # Body text
            story.append(Paragraph(line, styles['CustomBody']))
            
    try:
        doc.build(story)
    except Exception as e:
        print(f"PDF Build Error: {e}")
        return b""
        
    buffer.seek(0)
    return buffer.getvalue()
