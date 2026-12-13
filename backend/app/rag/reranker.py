"""Stage-2 reranker for refining candidate chunks retrieved by Hybrid Search."""

import re
from typing import Protocol

from app.rag.loader import SopChunk
from app.rag.retriever import RetrievalResult, tokenize_text


class Reranker(Protocol):
    """Protocol for stage-2 rerankers."""

    def rerank(
        self,
        query: str,
        candidates: list[RetrievalResult],
        top_k: int = 3,
    ) -> list[RetrievalResult]:
        """Re-score and return the top_k most relevant candidates."""


class LexicalOverlapReranker:
    """Offline stage-2 reranker combining token overlap with exact code/number boosts.

    Serves as a deterministic zero-API fallback; can be swapped for a
    cross-encoder or LLM reranker via the Reranker protocol.
    """

    @staticmethod
    def _exact_markers(text: str) -> set[str]:
        return set(re.findall(r"[A-Z]{2,}-\d*|\d+(?:[.,:]\d+)?%?", text))

    def _score_pair(self, query: str, chunk: SopChunk, base_score: float) -> float:
        q_tokens = set(tokenize_text(query))
        c_tokens = set(tokenize_text(chunk.content))
        if not q_tokens:
            return base_score

        overlap_ratio = len(q_tokens & c_tokens) / len(q_tokens)

        q_markers = self._exact_markers(query)
        c_markers = self._exact_markers(chunk.content)
        marker_bonus = 0.35 * len(q_markers & c_markers)

        return overlap_ratio + marker_bonus + (0.1 * base_score)

    def rerank(
        self,
        query: str,
        candidates: list[RetrievalResult],
        top_k: int = 3,
    ) -> list[RetrievalResult]:
        scored = [
            (self._score_pair(query, res.chunk, res.score), res.chunk)
            for res in candidates
        ]
        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            RetrievalResult(chunk=chunk, score=float(score), rank=pos + 1)
            for pos, (score, chunk) in enumerate(scored[:top_k])
        ]
