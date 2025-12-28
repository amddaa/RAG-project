from __future__ import annotations

from typing import Any, Dict, List, Tuple


def _parse_number(value: str) -> float | None:
    try:
        return float(value.replace(",", "").strip())
    except (AttributeError, ValueError):
        return None


def parse_budget_items(raw: str) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for line in raw.splitlines():
        if not line.strip():
            continue
        parts = [part.strip() for part in line.split("|")]
        if len(parts) == 1:
            parts = [part.strip() for part in line.split(",")]
        parts = [p for p in parts if p]
        if not parts:
            continue
        item_name = parts[0]
        qty = _parse_number(parts[1]) if len(parts) > 1 else None
        unit_cost = _parse_number(parts[2]) if len(parts) > 2 else None
        total_cost = _parse_number(parts[3]) if len(parts) > 3 else None
        if total_cost is None and qty is not None and unit_cost is not None:
            total_cost = qty * unit_cost
        items.append(
            {
                "item": item_name,
                "qty": qty,
                "unit_cost": unit_cost,
                "total_cost": total_cost,
            }
        )
    return items


def normalize_answer(field: str, value: str) -> Any:
    if field == "requested_amount":
        return _parse_number(value)
    if field == "budget_items":
        return parse_budget_items(value)
    return value.strip()


def missing_required_fields(template: Dict[str, Any], answers: Dict[str, Any]) -> List[str]:
    required = template.get("required_fields", [])
    missing: List[str] = []
    for field in required:
        value = answers.get(field)
        if value is None:
            missing.append(field)
            continue
        if isinstance(value, str) and not value.strip():
            missing.append(field)
        if field == "requested_amount" and (value is None or value == 0):
            missing.append(field)
        if field == "budget_items" and (not isinstance(value, list) or len(value) == 0):
            missing.append(field)
    return missing


def next_question(template: Dict[str, Any], missing_fields: List[str]) -> Tuple[str | None, str | None]:
    if not missing_fields:
        return None, None
    field = missing_fields[0]
    question = template["fields"][field]["question"]
    return field, question


def intake_clarifier(state: Dict[str, Any]) -> Dict[str, Any]:
    template = state["template"]
    answers = dict(state.get("answers", {}))
    incoming_field = state.get("last_answer_field")
    incoming_value = state.get("last_answer_value")

    if incoming_field and incoming_value is not None:
        answers[incoming_field] = normalize_answer(incoming_field, incoming_value)

    missing = missing_required_fields(template, answers)
    field, question = next_question(template, missing)
    ready = len(missing) == 0

    return {
        "answers": answers,
        "missing_fields": missing,
        "next_question": question,
        "ready": ready,
        "last_answer_field": field,
    }
