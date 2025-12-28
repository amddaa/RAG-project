"""PDF renderer using ReportLab for the grant summary request."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Frame


TITLE_STYLE = ParagraphStyle(
    "Title",
    fontName="Times-Bold",
    fontSize=20,
    leading=24,
)
TEXT_STYLE = ParagraphStyle(
    "Body",
    fontName="Times-Roman",
    fontSize=11,
    leading=14,
)
LABEL_STYLE = ParagraphStyle(
    "Label",
    fontName="Times-Bold",
    fontSize=11,
    leading=14,
)


def _draw_box(c: canvas.Canvas, x: float, y: float, width: float, height: float) -> None:
    c.setStrokeColor(colors.black)
    c.setLineWidth(1.5)
    c.rect(x, y, width, height)


def render_pdf(data: dict[str, Any], output_path: Path, title: str) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(output_path), pagesize=LETTER)
    width, height = LETTER

    margin_x = 0.75 * inch
    current_y = height - 1 * inch

    c.setFont("Times-Bold", 22)
    c.drawString(margin_x, current_y, title)
    current_y -= 0.4 * inch

    c.setFont("Times-Roman", 10)
    c.drawString(margin_x, current_y, "Please limit descriptions to the space provided.")
    current_y -= 0.35 * inch

    c.setFont("Times-Bold", 11)
    c.drawString(margin_x, current_y, "Amount of Request (Dollar Amount Only)")
    current_y -= 0.2 * inch

    box_height = 0.5 * inch
    _draw_box(c, margin_x, current_y - box_height + 0.05 * inch, width - 2 * margin_x, box_height)
    c.setFont("Times-Roman", 11)
    c.drawString(margin_x + 0.2 * inch, current_y - 0.25 * inch, f"${data['requested_amount_usd']}")
    current_y -= 0.85 * inch

    c.setFont("Times-Bold", 11)
    c.drawString(
        margin_x,
        current_y,
        "Summary of Grant Request (One or two sentences explaining how the Amount of Request is to be used)",
    )
    current_y -= 0.2 * inch

    summary_box_height = 0.9 * inch
    _draw_box(c, margin_x, current_y - summary_box_height + 0.05 * inch, width - 2 * margin_x, summary_box_height)
    frame = Frame(
        margin_x + 0.15 * inch,
        current_y - summary_box_height + 0.15 * inch,
        width - 2 * margin_x - 0.3 * inch,
        summary_box_height - 0.2 * inch,
        showBoundary=0,
    )
    frame.addFromList([Paragraph(data["summary_1_2_sentences"], TEXT_STYLE)], c)
    current_y -= 1.35 * inch

    c.setFont("Times-Bold", 11)
    c.drawString(
        margin_x,
        current_y,
        "Detailed Summary of Grant Request (USAGE of ONLY the Grant Request — DO NOT Explain the Organization)",
    )
    current_y -= 0.2 * inch

    details_box_height = 4.2 * inch
    _draw_box(c, margin_x, current_y - details_box_height + 0.05 * inch, width - 2 * margin_x, details_box_height)
    detail_frame = Frame(
        margin_x + 0.15 * inch,
        current_y - details_box_height + 0.15 * inch,
        width - 2 * margin_x - 0.3 * inch,
        details_box_height - 0.2 * inch,
        showBoundary=0,
    )

    budget_lines = "<br/>".join(
        f"{item['item']}: ${item['amount_usd']}" for item in data.get("budget_items", [])
    )
    detail_content = (
        f"{data['detailed_summary_usage_only']}<br/><br/><b>Budget items:</b><br/>{budget_lines}"
        if budget_lines
        else data["detailed_summary_usage_only"]
    )
    detail_frame.addFromList([Paragraph(detail_content, TEXT_STYLE)], c)

    c.showPage()
    c.save()
    return output_path


__all__ = ["render_pdf"]
