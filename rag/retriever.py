"""Retrieval utilities for the RAG MVP."""
from __future__ import annotations

import os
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


class Retriever:
    def __init__(
        self,
        faiss_path: str | Path | None = None,
        npz_path: str | Path = DEFAULT_NPZ_PATH,
        top_k: int = DEFAULT_TOP_K,
        embedding_model: str = DEFAULT_EMBEDDING_MODEL,
    ) -> None:
        self.faiss_path = Path(
            faiss_path or os.environ.get("FAISS_INDEX_PATH", DEFAULT_FAISS_PATH)
        )
        self.npz_path = Path(npz_path)
        self.top_k = top_k
        self.embedding_model_name = embedding_model

        self._index = None
        self._texts: List[str] | None = None
        self._sources: List[str] | None = None
        self._embedder: SentenceTransformer | None = None

    def _load_npz(self) -> Tuple[List[str], List[str]]:
        if not self.npz_path.exists():
            raise RetrievalError(
                f"Missing NPZ mapping file: {self.npz_path}. Ensure it is present in the working directory."
            )
        data = np.load(self.npz_path, allow_pickle=True)
        keys = set(data.files)
        # Try common key names
        text_key_candidates = [
            "texts",
            "chunks",
            "text",
        ]
        source_key_candidates = ["sources", "source_paths", "source", "paths"]

        text_key = next((k for k in text_key_candidates if k in keys), None)
        source_key = next((k for k in source_key_candidates if k in keys), None)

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

    def _load_index(self) -> faiss.Index:
        if not self.faiss_path.exists():
            raise RetrievalError(
                f"FAISS index not found at {self.faiss_path}. Set FAISS_INDEX_PATH or place the file in the working directory."
            )
        index = faiss.read_index(str(self.faiss_path))
        return index

    def _load_embedder(self) -> SentenceTransformer:
        if self._embedder is None:
            self._embedder = SentenceTransformer(self.embedding_model_name)
        return self._embedder

    def ensure_assets(self) -> None:
        """Load index and mapping into memory."""
        if self._index is None:
            self._index = self._load_index()
        if self._texts is None or self._sources is None:
            self._texts, self._sources = self._load_npz()
        if len(self._texts) != self._index.ntotal:
            raise RetrievalError(
                "FAISS index size does not match NPZ mappings. Rebuild or verify files."
            )

    def embed_query(self, query: str) -> np.ndarray:
        embedder = self._load_embedder()
        embedding = embedder.encode([query], convert_to_numpy=True)[0].astype("float32")
        return embedding

    def search(self, query: str, top_k: int | None = None) -> List[Dict[str, object]]:
        self.ensure_assets()
        k = top_k or self.top_k
        query_vec = self.embed_query(query)
        distances, indices = self._index.search(np.array([query_vec]), k)

        results = []
        for rank, (idx, dist) in enumerate(zip(indices[0], distances[0]), start=1):
            if idx == -1:
                continue
            text = self._texts[idx]
            source = self._sources[idx]
            results.append(
                {
                    "rank": rank,
                    "index": int(idx),
                    "distance": float(dist),
                    "score": float(dist),  # For UI compatibility
                    "text": text,
                    "source": source,
                }
            )
        return results


def get_default_retriever() -> Retriever:
    return Retriever()


__all__ = ["Retriever", "RetrievalError", "get_default_retriever"]
