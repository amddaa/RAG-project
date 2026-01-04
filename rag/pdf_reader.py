from pypdf import PdfReader
from typing import Optional

def extract_pdf_text(file_path_or_buffer) -> str:
    """
    Extracts text from a PDF file path or file-like object.
    Limit to first 5 pages to avoid context overflow for template analysis.
    """
    try:
        reader = PdfReader(file_path_or_buffer)
        text = ""
        # Limit to 10 pages max for the template analysis to prevent token overload
        max_pages = min(len(reader.pages), 10)
        
        for i in range(max_pages):
            page = reader.pages[i]
            extracted = page.extract_text()
            if extracted:
                text += extracted + "\n\n"
        
        return text
    except Exception as e:
        print(f"Error reading PDF: {e}")
        return ""
