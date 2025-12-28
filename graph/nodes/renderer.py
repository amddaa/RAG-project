from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from render.pdf_reportlab import build_pdf, build_preview_text


class RenderError(RuntimeError):
    """Raised when rendering fails."""


def renderer(state: Dict[str, Any]) -> Dict[str, Any]:
    draft = state.get("draft", {})
    output_path = Path("outputs") / "grant_summary_request.pdf"
    pdf_path = build_pdf(draft, output_path)
    preview_text = build_preview_text(draft)
    return {"pdf_path": str(pdf_path), "preview_text": preview_text}
