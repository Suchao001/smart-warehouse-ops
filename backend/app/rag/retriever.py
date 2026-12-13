"""BM25, Vector, and Hybrid RRF retriever for warehouse SOP chunks."""

import re
from dataclasses import dataclass
from typing import Protocol

import numpy as np
from rank_bm25 import BM25Okapi

from app.rag.loader import SopChunk


def tokenize_text(text: str) -> list[str]:
    """Tokenize mixed Thai/English text into words and character 3-grams.

    Character 3-grams handle Thai text without whitespace boundaries while
    alphanumeric tokens preserve exact codes like CLR-, EXP-, and 5%.
    """
    lowered = text.lower()
    word_tokens = re.findall(r"[a-z0-9\-]+%?", lowered)
    compact = re.sub(r"\s+", "", lowered)
    char_ngrams = [compact[i : i + 3] for i in range(max(0, len(compact) - 2))]
    return word_tokens + char_ngrams


class Embedder(Protocol):
    """Protocol for pluggable text embedding providers."""

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        """Return an L2-normalized 2D float array of shape (len(texts), dim)."""

    def embed_query(self, text: str) -> np.ndarray:
        """Return an L2-normalized 1D float array of shape (dim,)."""


class CharNgramEmbedder:
    """Lightweight offline embedder using hashed character 3-gram TF vectors."""

    def __init__(self, dim: int = 256) -> None:
        self.dim = dim

    def _encode_one(self, text: str) -> np.ndarray:
        vec = np.zeros(self.dim, dtype=np.float32)
        for token in tokenize_text(text):
            idx = hash(token) % self.dim
            vec[idx] += 1.0
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec /= norm
        return vec

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        return np.vstack([self._encode_one(t) for t in texts])

    def embed_query(self, text: str) -> np.ndarray:
        return self._encode_one(text)


@dataclass(frozen=True)
class RetrievalResult:
    """Single retrieved chunk with similarity/fusion score and 1-based rank."""

    chunk: SopChunk
    score: float
    rank: int


class HybridRetriever:
    """Supports v1 (vector-only) and v2 (BM25 + vector with RRF)."""

    def __init__(
        self,
        chunks: list[SopChunk],
        embedder: Embedder | None = None,
    ) -> None:
        self.chunks = chunks
        self.embedder = embedder or CharNgramEmbedder()

        tokenized_corpus = [tokenize_text(c.content) for c in chunks]
        self._bm25 = BM25Okapi(tokenized_corpus)
        self._doc_vectors = self.embedder.embed_documents([c.content for c in chunks])

    def search_vector(self, query: str, top_k: int = 3) -> list[RetrievalResult]:
        """Rank chunks by cosine similarity (dot product of normalized vectors)."""
        q_vec = self.embedder.embed_query(query)
        scores = self._doc_vectors @ q_vec
        ranked_indices = np.argsort(scores)[::-1][:top_k]
        return [
            RetrievalResult(
                chunk=self.chunks[int(idx)],
                score=float(scores[int(idx)]),
                rank=pos + 1,
            )
            for pos, idx in enumerate(ranked_indices)
        ]

    def search_bm25(self, query: str, top_k: int = 3) -> list[RetrievalResult]:
        """Rank chunks by BM25 keyword relevance."""
        q_tokens = tokenize_text(query)
        scores = self._bm25.get_scores(q_tokens)
        ranked_indices = np.argsort(scores)[::-1][:top_k]
        return [
            RetrievalResult(
                chunk=self.chunks[int(idx)],
                score=float(scores[int(idx)]),
                rank=pos + 1,
            )
            for pos, idx in enumerate(ranked_indices)
        ]

    def search_hybrid(
        self,
        query: str,
        top_k: int = 3,
        rrf_k: int = 60,
    ) -> list[RetrievalResult]:
        """Combine BM25 and Vector rankings using Reciprocal Rank Fusion (RRF)."""
        pool_size = len(self.chunks)
        bm25_results = self.search_bm25(query, top_k=pool_size)
        vec_results = self.search_vector(query, top_k=pool_size)

        rrf_scores: dict[str, float] = {}
        chunk_by_id: dict[str, SopChunk] = {}

        for res in bm25_results:
            cid = res.chunk.chunk_id
            chunk_by_id[cid] = res.chunk
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (rrf_k + res.rank)

        for res in vec_results:
            cid = res.chunk.chunk_id
            chunk_by_id[cid] = res.chunk
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (rrf_k + res.rank)

        sorted_ids = sorted(rrf_scores, key=lambda cid: rrf_scores[cid], reverse=True)[:top_k]
        return [
            RetrievalResult(
                chunk=chunk_by_id[cid],
                score=rrf_scores[cid],
                rank=pos + 1,
            )
            for pos, cid in enumerate(sorted_ids)
        ]

    def retrieve(self, query: str, mode: str = "v2", top_k: int = 3) -> list[RetrievalResult]:
        """Dispatch retrieval by version: v1 (vector), v2 (hybrid), or v3 (hybrid + rerank)."""
        if mode == "v1":
            return self.search_vector(query, top_k=top_k)
        if mode == "v2":
            return self.search_hybrid(query, top_k=top_k)
        if mode == "v3":
            from app.rag.reranker import LexicalOverlapReranker

            candidates = self.search_hybrid(query, top_k=max(top_k * 2, 6))
            return LexicalOverlapReranker().rerank(query, candidates, top_k=top_k)
        raise ValueError(f"Unsupported retrieval mode: {mode}")
