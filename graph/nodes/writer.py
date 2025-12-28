from __future__ import annotations

import json
from typing import Any, Dict

from rag.ollama import OllamaError, generate
from rag.prompts import build_writer_prompt


class WriterError(RuntimeError):
    """Raised when writer output cannot be parsed."""


def writer(state: Dict[str, Any]) -> Dict[str, Any]:
    template = state["template"]
    answers = state.get("answers", {})
    evidence_pack = state.get("evidence_pack", [])
    fixes = state.get("issues", [])

    prompt = build_writer_prompt(template, answers, evidence_pack, fixes)
    response = generate(prompt, temperature=0.2)
    try:
        draft = json.loads(response)
    except json.JSONDecodeError as exc:
        raise WriterError("Writer did not return valid JSON.") from exc

    return {"draft": draft}
