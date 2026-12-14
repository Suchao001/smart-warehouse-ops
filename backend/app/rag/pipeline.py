"""End-to-end RAG generation pipeline with OpenRouter support and out-of-scope guard."""

import os
import time
from dataclasses import dataclass
from typing import Protocol

import httpx
from dotenv import load_dotenv

from app.observability import trace_span
from app.rag.retriever import HybridRetriever, RetrievalResult

load_dotenv()

SYSTEM_PROMPT = """คุณคือผู้ช่วยฝ่ายปฏิบัติการคลังสินค้า (Warehouse Ops Copilot)
กติกาในการตอบ:
1. ตอบโดยอ้างอิงเฉพาะข้อมูลจาก "เอกสารอ้างอิง" ที่แนบให้เท่านั้น ห้ามคาดเดาหรือแต่งข้อมูลเพิ่มเอง
2. ท้ายคำตอบให้ระบุชื่อไฟล์อ้างอิงในวงเล็บเหลี่ยม เช่น [warehouse_receiving_sop.md]
3. หากเอกสารที่แนบไม่มีคำตอบของคำถามนั้น ให้ตอบตรงๆ ว่า "ไม่พบข้อมูลในเอกสาร SOP คลังสินค้าที่มีอยู่" โดยไม่ต้องอ้างอิงไฟล์"""


class LLMClient(Protocol):
    """Protocol for LLM chat completion clients."""

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Return generated text given system and user prompts."""


class OpenRouterLLMClient:
    """OpenRouter chat completions client over HTTP."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY", "")
        self.model = model or os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
        self.timeout_seconds = timeout_seconds

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        if not self.api_key:
            raise RuntimeError("OPENROUTER_API_KEY is not set in environment or .env")

        response = httpx.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "temperature": 0.0,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()


class MockLLMClient:
    """Deterministic offline LLM client for unit tests."""

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        if "ไม่พบข้อมูล" in user_prompt or "ค่าเดินทาง" in user_prompt:
            return "ไม่พบข้อมูลในเอกสาร SOP คลังสินค้าที่มีอยู่"
        return "อ้างอิงตามเอกสาร SOP ที่แนบมา [order_fulfillment_and_returns.md]"


@dataclass(frozen=True)
class RagResponse:
    """Structured output from the RAG pipeline."""

    answer: str
    citations: list[str]
    mode: str
    latency_ms: float
    retrieved_chunks: list[RetrievalResult]


def build_augmented_prompt(question: str, results: list[RetrievalResult]) -> str:
    """Format retrieved chunks into a grounded user prompt."""
    context_blocks = [
        f"[{res.chunk.source_file} | {res.chunk.section}]\n{res.chunk.content}"
        for res in results
    ]
    context_text = "\n\n---\n\n".join(context_blocks)
    return f"เอกสารอ้างอิง:\n{context_text}\n\nคำถาม: {question}"


class RagPipeline:
    """Orchestrates retrieval, prompt augmentation, and LLM generation."""

    def __init__(
        self,
        retriever: HybridRetriever,
        llm_client: LLMClient | None = None,
    ) -> None:
        self.retriever = retriever
        self.llm_client = llm_client or OpenRouterLLMClient()

    def ask(self, question: str, mode: str = "v3", top_k: int = 3) -> RagResponse:
        """Retrieve relevant SOP chunks and generate a grounded answer."""
        with trace_span("rag.ask", {"rag.mode": mode, "rag.top_k": top_k}) as root_span:
            start = time.perf_counter()
            with trace_span("rag.retrieve", {"rag.mode": mode}):
                results = self.retriever.retrieve(question, mode=mode, top_k=top_k)

            user_prompt = build_augmented_prompt(question, results)
            with trace_span("rag.llm.generate"):
                answer = self.llm_client.generate(SYSTEM_PROMPT, user_prompt)

            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            root_span.set_attribute("rag.latency_ms", latency_ms)

            if "ไม่พบข้อมูลในเอกสาร SOP" in answer:
                citations: list[str] = []
            else:
                citations = list(
                    dict.fromkeys(
                        res.chunk.source_file
                        for res in results
                        if res.chunk.source_file in answer
                    )
                )
                if not citations:
                    citations = list(
                        dict.fromkeys(res.chunk.source_file for res in results[:1])
                    )

            root_span.set_attribute("rag.citations_count", len(citations))
            return RagResponse(
                answer=answer,
                citations=citations,
                mode=mode,
                latency_ms=latency_ms,
                retrieved_chunks=results,
            )
