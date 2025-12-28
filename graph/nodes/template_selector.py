from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

TEMPLATE_PATH = Path("templates")


def load_template(template_id: str) -> Dict[str, Any]:
    path = TEMPLATE_PATH / f"{template_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"Template not found: {path}")
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def template_selector(state: Dict[str, Any]) -> Dict[str, Any]:
    template_id = state.get("template_id", "grant_summary_request")
    template = load_template(template_id)
    return {"template": template, "template_id": template_id}
