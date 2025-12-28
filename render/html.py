"""HTML rendering helpers for template-driven output."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"


def load_template_schema(template_id: str) -> dict[str, Any]:
    schema_path = TEMPLATES_DIR / f"{template_id}.json"
    if not schema_path.exists():
        raise FileNotFoundError(f"Template schema not found at {schema_path}")
    return json.loads(schema_path.read_text(encoding="utf-8"))


def render_html(template_name: str, data: dict[str, Any], title: str) -> str:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template(template_name)
    return template.render(title=title, **data)


__all__ = ["render_html", "load_template_schema", "TEMPLATES_DIR"]
