"""Simple HTML rendering for proposals."""
from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"


def list_templates() -> list[str]:
    templates = sorted(path.name for path in TEMPLATES_DIR.glob("*.html"))
    if not templates:
        raise FileNotFoundError(
            f"No HTML templates found in {TEMPLATES_DIR}. Add at least one .html file."
        )
    return templates


def render_template(template_name: str, content: str, title: str = "Demo Proposal") -> str:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template(template_name)
    return template.render(title=title, body=content)


__all__ = ["list_templates", "render_template", "TEMPLATES_DIR"]
