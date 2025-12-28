from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from rag.retriever import RetrievalError, search


def _dedupe_sources(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    deduped: List[Dict[str, Any]] = []
    for item in results:
        source = Path(str(item.get("source", ""))).name
        text = str(item.get("text", ""))
        key = (source, text[:120])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(item)
    return deduped


def rag_retriever(state: Dict[str, Any]) -> Dict[str, Any]:
    idea = state.get("idea", "")
    if not idea:
        raise RetrievalError("No project idea provided for retrieval.")
    results = search(idea)
    deduped = _dedupe_sources(results)
    max_chars = 8000
    total = 0
    evidence_pack = []
    for item in deduped:
        text = str(item["text"]).strip()
        if not text:
            continue
        if total + len(text) > max_chars:
            text = text[: max_chars - total]
        evidence_pack.append(
            {
                "rank": item["rank"],
                "source": Path(str(item["source"])).name,
                "text": text,
                "distance": item["distance"],
            }
        )
        total += len(text)
        if total >= max_chars:
            break
    sources = sorted({item["source"] for item in evidence_pack})
    return {"evidence_pack": evidence_pack, "sources": sources}
