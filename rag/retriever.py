from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Tuple

import faiss  # type: ignore
import numpy as np
from sentence_transformers import SentenceTransformer

DEFAULT_FAISS_PATH = "kg_texts_sources.faiss"
DEFAULT_NPZ_PATH = "kg_texts_sources.npz"
DEFAULT_TOP_K = 8
DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


class RetrievalError(RuntimeError):
    """Raised when required retrieval assets are missing or invalid."""


def _resolve_faiss_path(path: str | None) -> Path:
    return Path(path or os.environ.get("FAISS_INDEX_PATH", DEFAULT_FAISS_PATH))


@lru_cache(maxsize=1)
def _load_embedder(model_name: str) -> SentenceTransformer:
    return SentenceTransformer(model_name)


@lru_cache(maxsize=1)
def _load_index(path: str) -> faiss.Index:
    faiss_path = Path(path)
    if not faiss_path.exists():
        raise RetrievalError(
            f"FAISS index not found at {faiss_path}. Set FAISS_INDEX_PATH or place the file in the working directory."
        )
    return faiss.read_index(str(faiss_path))


@lru_cache(maxsize=1)
def _load_npz(path: str) -> Tuple[List[str], List[str]]:
    npz_path = Path(path)
    if not npz_path.exists():
        raise RetrievalError(
            f"Missing NPZ mapping file: {npz_path}. Ensure it is present in the working directory."
        )
    data = np.load(npz_path, allow_pickle=True)
    keys = set(data.files)
    text_key = "texts" if "texts" in keys else None
    source_key = "sources" if "sources" in keys else None
    if text_key is None or source_key is None:
        raise RetrievalError(
            f"NPZ file keys not recognized. Found keys: {sorted(keys)}."
        )
    texts = data[text_key].tolist()
    sources = data[source_key].tolist()
    if len(texts) != len(sources):
        raise RetrievalError(
            "Mismatch between number of texts and sources in NPZ mapping."
        )
    return texts, sources


def embed_query(query: str, model_name: str = DEFAULT_EMBEDDING_MODEL) -> np.ndarray:
    embedder = _load_embedder(model_name)
    embedding = embedder.encode([query], convert_to_numpy=True)[0].astype("float32")
    return embedding


def search(
    query: str,
    top_k: int = DEFAULT_TOP_K,
    faiss_path: str | None = None,
    npz_path: str = DEFAULT_NPZ_PATH,
    embedding_model: str = DEFAULT_EMBEDDING_MODEL,
) -> List[Dict[str, object]]:
    faiss_path_resolved = _resolve_faiss_path(faiss_path)
    index = _load_index(str(faiss_path_resolved))
    texts, sources = _load_npz(str(npz_path))
    if len(texts) != index.ntotal:
        raise RetrievalError(
            "FAISS index size does not match NPZ mappings. Rebuild or verify files."
        )
    query_vec = embed_query(query, model_name=embedding_model)
    distances, indices = index.search(np.array([query_vec]), top_k)
    results: List[Dict[str, object]] = []
    for rank, (idx, dist) in enumerate(zip(indices[0], distances[0]), start=1):
        if idx == -1:
            continue
        results.append(
            {
                "rank": rank,
                "index": int(idx),
                "distance": float(dist),
                "text": texts[idx],
                "source": sources[idx],
            }
        )
    return results


__all__ = ["search", "RetrievalError", "DEFAULT_TOP_K", "DEFAULT_FAISS_PATH"]
