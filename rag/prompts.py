"""Prompt construction helpers."""
from __future__ import annotations

from typing import List

SECTION_PROMPT = """You are a grounded assistant.
Use ONLY the provided context. If information is missing, list missing inputs explicitly.
Respond in English using concise Markdown.

Context:
{context}

User request:
{query}

Write sections: Summary, Aims, Approach, Risks. Each section should be bulletized and reference only the context."""

PROPOSAL_PROMPT = """You are a grounded assistant drafting a short demo proposal.
Use ONLY the provided context. If something is missing, list it clearly under "Missing info".
Respond in English with Markdown headings.

Context:
{context}

User request:
{query}

Write sections: Title, Overview, Objectives, Approach, Data/Sources, Risk & Mitigations, Next Steps."""


def build_prompt(query: str, context_chunks: List[str], mode: str) -> str:
    context = "\n\n".join(context_chunks)
    if mode == "sections":
        return SECTION_PROMPT.format(context=context, query=query)
    return PROPOSAL_PROMPT.format(context=context, query=query)


__all__ = ["build_prompt", "SECTION_PROMPT", "PROPOSAL_PROMPT"]
