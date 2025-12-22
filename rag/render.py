"""Simple HTML rendering for proposals."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from jinja2 import Environment, FileSystemLoader, select_autoescape

TEMPLATE_PATH = Path(__file__).resolve().parent.parent / "templates" / "proposal.html"

def render_proposal_html(content: str, title: str = "Demo Proposal") -> str:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATE_PATH.parent)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template(TEMPLATE_PATH.name)
    return template.render(title=title, body=content)


__all__ = ["render_proposal_html", "TEMPLATE_PATH"]
