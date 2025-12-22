"""Local LLM (Ollama) client for grounded generation."""
from __future__ import annotations

import os
import requests
from typing import Generator

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/generate")
DEFAULT_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.1:8b")


class LLMError(RuntimeError):
    pass


def stream_generate(prompt: str, model: str | None = None) -> Generator[str, None, None]:
    payload = {
        "model": model or DEFAULT_MODEL,
        "prompt": prompt,
        "stream": True,
        "options": {"temperature": 0.2},
    }
    try:
        with requests.post(OLLAMA_URL, json=payload, stream=True, timeout=600) as resp:
            if resp.status_code != 200:
                raise LLMError(
                    f"Ollama request failed: {resp.status_code} {resp.text}"
                )
            for line in resp.iter_lines():
                if not line:
                    continue
                import json

                data = json.loads(line.decode())
                token = data.get("response")
                if token:
                    yield token
    except requests.exceptions.ConnectionError as exc:
        raise LLMError(
            "Could not reach Ollama at http://localhost:11434. Is it running?"
        ) from exc


def generate(prompt: str, model: str | None = None) -> str:
    return "".join(stream_generate(prompt, model=model))


__all__ = ["stream_generate", "generate", "LLMError", "DEFAULT_MODEL", "OLLAMA_URL"]
