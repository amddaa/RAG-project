from __future__ import annotations

import json
from typing import Any, Dict, List

from rag.ollama import OllamaError, generate
from rag.prompts import build_judge_prompt


class JudgeError(RuntimeError):
    """Raised when judge output cannot be parsed."""


def _required_fields_missing(template: Dict[str, Any], draft: Dict[str, Any]) -> List[str]:
    missing: List[str] = []
    for field in template.get("required_fields", []):
        value = draft.get(field)
        if value is None:
            missing.append(field)
            continue
        if isinstance(value, str) and not value.strip():
            missing.append(field)
        if field == "budget_items" and (not isinstance(value, list) or len(value) == 0):
            missing.append(field)
    return missing


def _budget_mismatch(draft: Dict[str, Any], tolerance: float = 1.0) -> str | None:
    requested = draft.get("requested_amount")
    try:
        requested_value = float(requested)
    except (TypeError, ValueError):
        return "Requested amount is missing or non-numeric."

    budget_items = draft.get("budget_items", [])
    total = 0.0
    for item in budget_items:
        try:
            total += float(item.get("total_cost", 0))
        except (TypeError, ValueError):
            return "One or more budget item totals are missing or non-numeric."
    if abs(total - requested_value) > tolerance:
        return f"Budget total (${total:,.2f}) does not match requested amount (${requested_value:,.2f})."
    return None


def _grounding_issues(
    template: Dict[str, Any], draft: Dict[str, Any], evidence_pack: List[Dict[str, Any]]
) -> List[str]:
    prompt = build_judge_prompt(template, draft, evidence_pack)
    response = generate(prompt, temperature=0.1)
    try:
        payload = json.loads(response)
    except json.JSONDecodeError as exc:
        raise JudgeError("Judge did not return valid JSON.") from exc
    unsupported = payload.get("unsupported_claims", [])
    return [str(item) for item in unsupported]


def judge(state: Dict[str, Any]) -> Dict[str, Any]:
    template = state["template"]
    draft = state.get("draft", {})
    evidence_pack = state.get("evidence_pack", [])
    issues: List[str] = []

    missing = _required_fields_missing(template, draft)
    if missing:
        issues.append(
            "Missing required fields in draft: " + ", ".join(sorted(missing))
        )

    budget_issue = _budget_mismatch(draft)
    if budget_issue:
        issues.append(budget_issue)

    grounding = _grounding_issues(template, draft, evidence_pack)
    if grounding:
        issues.append("Unsupported claims: " + "; ".join(grounding))

    iteration = int(state.get("iteration", 0))
    needs_revision = len(issues) > 0
    return {
        "issues": issues,
        "iteration": iteration + 1,
        "needs_revision": needs_revision,
    }
