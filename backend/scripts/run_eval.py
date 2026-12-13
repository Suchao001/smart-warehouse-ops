"""Benchmark script comparing v1 (Vector), v2 (Hybrid), and v3 (Hybrid + Reranker) on eval_set.json."""

import json
from pathlib import Path

from app.rag.loader import load_sop_chunks
from app.rag.pipeline import OpenRouterLLMClient, RagPipeline
from app.rag.retriever import HybridRetriever

EVAL_SET_PATH = Path(__file__).resolve().parents[2] / "data" / "eval" / "eval_set.json"

JUDGE_SYSTEM_PROMPT = """คุณคือผู้ประเมินคุณภาพคำตอบ RAG (LLM-as-a-Judge)
เปรียบเทียบ "คำตอบจากระบบ" กับ "คำตอบอ้างอิง (Ground Truth)"
ตอบเพียงคำเดียวเท่านั้น: PASS หรือ FAIL
- PASS: คำตอบจากระบบมีใจความสำคัญและตัวเลข/เงื่อนไขตรงกับ Ground Truth (หรือปฏิเสธถูกต้องในกรณีไม่มีข้อมูล)
- FAIL: คำตอบผิด, ขาดเงื่อนไขสำคัญ, หรือแต่งเรื่องขึ้นเอง"""


def judge_answer(
    llm: OpenRouterLLMClient,
    question: str,
    ground_truth: str,
    answer: str,
) -> bool:
    """Use discrete PASS/FAIL LLM-as-a-Judge scoring."""
    prompt = (
        f"คำถาม: {question}\n"
        f"Ground Truth: {ground_truth}\n"
        f"คำตอบจากระบบ: {answer}\n"
        "ตัดสิน (PASS หรือ FAIL):"
    )
    verdict = llm.generate(JUDGE_SYSTEM_PROMPT, prompt).strip().upper()
    return verdict.startswith("PASS")


def run_benchmark() -> None:
    items = json.loads(EVAL_SET_PATH.read_text(encoding="utf-8"))
    retriever = HybridRetriever(chunks=load_sop_chunks())
    llm = OpenRouterLLMClient()
    pipeline = RagPipeline(retriever=retriever, llm_client=llm)

    print(f"Running benchmark on {len(items)} questions (model={llm.model})...\n")
    summary_rows: list[str] = []

    for mode in ("v1", "v2", "v3"):
        pos_total = 0
        hit_at_3 = 0
        passed = 0
        latencies: list[float] = []

        for item in items:
            res = pipeline.ask(item["question"], mode=mode, top_k=3)
            latencies.append(res.latency_ms)

            expected = item["expected_source"]
            if expected is not None:
                pos_total += 1
                if expected in [r.chunk.source_file for r in res.retrieved_chunks]:
                    hit_at_3 += 1

            if judge_answer(llm, item["question"], item["ground_truth"], res.answer):
                passed += 1

        avg_lat_s = sum(latencies) / len(latencies) / 1000.0
        row = (
            f"{mode}: Hit@3={hit_at_3}/{pos_total} ({hit_at_3 / pos_total:.0%}) | "
            f"Pass={passed}/{len(items)} ({passed / len(items):.0%}) | "
            f"Avg Latency={avg_lat_s:.2f}s"
        )
        print(row)
        summary_rows.append(row)


if __name__ == "__main__":
    run_benchmark()
