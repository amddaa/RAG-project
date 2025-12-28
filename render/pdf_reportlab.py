from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _budget_table(budget_items: List[Dict[str, Any]]):
    data = [["Item", "Qty", "Unit Cost", "Total Cost"]]
    for item in budget_items:
        data.append(
            [
                str(item.get("item", "")),
                str(item.get("qty", "")) if item.get("qty") is not None else "",
                str(item.get("unit_cost", "")) if item.get("unit_cost") is not None else "",
                str(item.get("total_cost", "")),
            ]
        )
    table = Table(data, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return table


def build_pdf(draft: Dict[str, Any], output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=LETTER,
        rightMargin=54,
        leftMargin=54,
        topMargin=54,
        bottomMargin=54,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "Title", parent=styles["Title"], fontSize=18, alignment=1
    )
    header_style = ParagraphStyle(
        "Header", parent=styles["Heading2"], spaceBefore=12
    )
    body_style = styles["BodyText"]

    story = []
    story.append(Paragraph("GRANT SUMMARY REQUEST", title_style))
    story.append(Spacer(1, 0.2 * inch))

    requested = draft.get("requested_amount", "")
    story.append(Paragraph(f"Requested Amount: ${requested}", header_style))

    if draft.get("project_title"):
        story.append(Paragraph(f"Project Title: {draft.get('project_title')}", body_style))
    if draft.get("organization"):
        story.append(Paragraph(f"Organization: {draft.get('organization')}", body_style))
    if draft.get("applicant_name"):
        story.append(Paragraph(f"Applicant: {draft.get('applicant_name')}", body_style))

    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph("Short Description", header_style))
    story.append(Paragraph(str(draft.get("short_description", "")), body_style))

    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph("Detailed Use of Funds", header_style))
    details = draft.get("detailed_use_of_funds", [])
    if isinstance(details, list):
        for paragraph in details:
            story.append(Paragraph(str(paragraph), body_style))
            story.append(Spacer(1, 0.1 * inch))
    else:
        story.append(Paragraph(str(details), body_style))

    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph("Itemized Budget", header_style))
    story.append(_budget_table(draft.get("budget_items", [])))

    optional_lines = []
    if draft.get("timeline"):
        optional_lines.append(f"Timeline: {draft.get('timeline')}")
    if draft.get("location"):
        optional_lines.append(f"Location: {draft.get('location')}")
    if draft.get("contact_email"):
        optional_lines.append(f"Contact: {draft.get('contact_email')}")
    if optional_lines:
        story.append(Spacer(1, 0.2 * inch))
        story.append(Paragraph("Additional Details", header_style))
        for line in optional_lines:
            story.append(Paragraph(line, body_style))

    doc.build(story)
    return output_path


def build_preview_text(draft: Dict[str, Any]) -> str:
    lines = [
        "# Grant Summary Request",
        "",
        f"Requested Amount: ${draft.get('requested_amount', '')}",
        "",
    ]
    if draft.get("short_description"):
        lines.append("## Short Description")
        lines.append(str(draft.get("short_description")))
        lines.append("")
    if draft.get("detailed_use_of_funds"):
        lines.append("## Detailed Use of Funds")
        details = draft.get("detailed_use_of_funds")
        if isinstance(details, list):
            lines.extend([str(item) for item in details])
        else:
            lines.append(str(details))
        lines.append("")
    if draft.get("budget_items"):
        lines.append("## Itemized Budget")
        for item in draft.get("budget_items", []):
            lines.append(
                f"- {item.get('item')} | Qty: {item.get('qty', '')} | Unit: {item.get('unit_cost', '')} | Total: {item.get('total_cost', '')}"
            )
    return "\n".join(lines)
