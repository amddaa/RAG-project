from __future__ import annotations

from typing import Any, Dict, List, Optional, TypedDict


class EvidenceChunk(TypedDict):
    rank: int
    source: str
    text: str
    distance: float


class GrantState(TypedDict, total=False):
    template_id: str
    template: Dict[str, Any]
    idea: str
    answers: Dict[str, Any]
    missing_fields: List[str]
    next_question: Optional[str]
    ready: bool
    evidence_pack: List[EvidenceChunk]
    draft: Dict[str, Any]
    issues: List[str]
    iteration: int
    pdf_path: Optional[str]
    preview_text: Optional[str]
    sources: List[str]
