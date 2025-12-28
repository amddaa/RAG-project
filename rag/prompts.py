from __future__ import annotations

import json
from typing import Any, Dict, List


def _format_evidence(evidence_pack: List[Dict[str, Any]]) -> str:
    lines = []
    for idx, item in enumerate(evidence_pack, start=1):
        source = item.get("source", "unknown")
        text = item.get("text", "").strip().replace("\n", " ")
        lines.append(f"[{idx}] {source}: {text}")
    return "\n".join(lines)


def build_writer_prompt(
    template: Dict[str, Any],
    answers: Dict[str, Any],
    evidence_pack: List[Dict[str, Any]],
    fixes: List[str] | None = None,
) -> str:
    schema = {
        "project_title": "string",
        "applicant_name": "string or null",
        "organization": "string or null",
        "requested_amount": "number",
        "short_description": "string (1-2 sentences)",
        "detailed_use_of_funds": "array of paragraphs",
        "budget_items": [
            {
                "item": "string",
                "qty": "number or null",
                "unit_cost": "number or null",
                "total_cost": "number",
            }
        ],
        "timeline": "string or null",
        "location": "string or null",
        "contact_email": "string or null",
    }

    fix_text = "\n".join(fixes or [])
    evidence_text = _format_evidence(evidence_pack)
    return (
        "You are drafting a grant summary request based ONLY on the provided inputs and evidence.\n"
        "If any required detail is missing, explicitly write 'Missing inputs' in that field instead of inventing.\n"
        "Respond with ONLY valid JSON matching the schema.\n\n"
        f"Template title: {template.get('title')}\n"
        f"Required fields: {', '.join(template.get('required_fields', []))}\n"
        f"User inputs (JSON): {json.dumps(answers, indent=2)}\n"
        f"Evidence pack:\n{evidence_text}\n"
        f"Requested fixes (if any):\n{fix_text or 'None'}\n\n"
        "JSON schema:\n"
        f"{json.dumps(schema, indent=2)}\n"
    )


def build_judge_prompt(
    template: Dict[str, Any],
    draft: Dict[str, Any],
    evidence_pack: List[Dict[str, Any]],
) -> str:
    evidence_text = _format_evidence(evidence_pack)
    return (
        "You are a strict reviewer verifying grounding and completeness.\n"
        "List any claims in the draft that are NOT supported by the evidence pack.\n"
        "If everything is supported, return an empty list.\n"
        "Return ONLY valid JSON with keys: unsupported_claims (list of strings).\n\n"
        f"Template title: {template.get('title')}\n"
        f"Draft JSON: {json.dumps(draft, indent=2)}\n"
        f"Evidence pack:\n{evidence_text}\n"
    )
