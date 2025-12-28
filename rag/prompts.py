"""Prompt construction helpers for structured JSON output."""
from __future__ import annotations

import json
from typing import Any


def build_json_prompt(
    schema: dict[str, Any],
    context: str,
    user_inputs: dict[str, Any],
) -> str:
    schema_json = json.dumps(schema, indent=2)
    inputs_json = json.dumps(user_inputs, indent=2)
    return f"""You are a strict JSON generator for a grant summary template.
Use ONLY the provided context and user inputs. If something is missing, infer conservatively.
Output MUST be valid JSON only. Do not include markdown or commentary.
Keys must match the template schema exactly and include all required fields.

Template schema:
{schema_json}

User inputs:
{inputs_json}

Retrieved context:
{context}

Rules:
- summary_1_2_sentences must be 1-2 sentences.
- detailed_summary_usage_only must describe how funds will be used; do NOT describe the organization.
- budget_items must be a list of objects with keys: item, amount_usd.
- requested_amount_usd must be numeric and equal to the sum of budget_items amounts.

Return only the JSON object."""


def build_json_repair_prompt(schema: dict[str, Any], bad_json: str) -> str:
    schema_json = json.dumps(schema, indent=2)
    return f"""You produced invalid JSON. Fix it and return ONLY valid JSON.
Keys must match the schema exactly and include all required fields.

Schema:
{schema_json}

Invalid JSON:
{bad_json}
"""


__all__ = ["build_json_prompt", "build_json_repair_prompt"]
