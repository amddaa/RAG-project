from __future__ import annotations

import json
import os
from typing import Any, Dict

import requests

DEFAULT_BASE_URL = "http://localhost:11434"
DEFAULT_MODEL = "llama3.1:8b"


class OllamaError(RuntimeError):
    """Raised when Ollama requests fail."""


def _post_json(url: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    try:
        response = requests.post(url, json=payload, timeout=120)
    except requests.RequestException as exc:
        raise OllamaError(f"Failed to reach Ollama at {url}: {exc}") from exc
    if response.status_code >= 400:
        raise OllamaError(
            f"Ollama error {response.status_code}: {response.text.strip()}"
        )
    try:
        return response.json()
    except json.JSONDecodeError as exc:
        raise OllamaError("Ollama returned invalid JSON.") from exc


def generate(
    prompt: str,
    model: str | None = None,
    temperature: float = 0.2,
    base_url: str | None = None,
) -> str:
    payload = {
        "model": model or os.environ.get("OLLAMA_MODEL", DEFAULT_MODEL),
        "prompt": prompt,
        "stream": False,
        "temperature": temperature,
    }
    url = f"{base_url or DEFAULT_BASE_URL}/api/generate"
    data = _post_json(url, payload)
    return data.get("response", "")


def list_models(base_url: str | None = None) -> Dict[str, Any]:
    url = f"{base_url or DEFAULT_BASE_URL}/api/tags"
    return _post_json(url, {})
