"use client";

import { useState } from "react";
import { Bot, Database, ExternalLink, FileText, Send, Wrench } from "lucide-react";
import { askCopilot, type AgentAskResponse } from "../lib/api";

interface CopilotPanelProps {
  onOpenSop: (filename: string) => void;
}

interface ChatMessage {
  role: "user" | "assistant";
  text: string;
  meta?: Omit<AgentAskResponse, "answer">;
}

const QUICK_PROMPTS = [
  "สินค้า SKU-002 เหลือกี่ชิ้น และต่ำกว่าเกณฑ์ไหม?",
  "สินค้า Clearance รหัส CLR- คืนได้ไหม?",
  "ของขาดเกิน 5% ต้องทำอย่างไร?",
];

export function CopilotPanel({ onOpenSop }: CopilotPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  async function sendQuestion(question: string) {
    const trimmed = question.trim();
    if (!trimmed || loading) return;

    setInput("");
    setErrorMsg(null);
    setMessages((prev) => [...prev, { role: "user", text: trimmed }]);
    setLoading(true);

    try {
      const res = await askCopilot(trimmed);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.answer,
          meta: {
            tool_used: res.tool_used,
            citations: res.citations,
            latency_ms: res.latency_ms,
          },
        },
      ]);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to reach Copilot");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex h-full min-h-[540px] flex-col rounded-lg border border-zinc-200 bg-white">
      <div className="border-b border-zinc-200 px-4 py-3">
        <div className="flex items-center gap-2">
          <Bot className="h-4 w-4 text-zinc-800" />
          <h2 className="text-sm font-semibold text-zinc-900">Ops Copilot</h2>
        </div>
        <p className="mt-0.5 text-xs text-zinc-500">
          Routes between SQLite stock/orders and Hybrid SOP RAG
        </p>
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        {messages.length === 0 && (
          <div className="space-y-2">
            <p className="text-xs font-medium text-zinc-500">
              Try a sample question:
            </p>
            <div className="flex flex-col gap-1.5">
              {QUICK_PROMPTS.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => void sendQuestion(q)}
                  className="rounded-md border border-zinc-200 bg-zinc-50 px-3 py-2 text-left text-xs text-zinc-700 transition-colors hover:border-zinc-300 hover:bg-zinc-100"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`rounded-lg px-3 py-2.5 text-sm ${
              msg.role === "user"
                ? "ml-8 bg-zinc-900 text-white"
                : "mr-4 border border-zinc-200 bg-zinc-50 text-zinc-900"
            }`}
          >
            <p className="whitespace-pre-wrap leading-relaxed">{msg.text}</p>

            {msg.meta && (
              <div className="mt-2 flex flex-wrap items-center gap-1.5 border-t border-zinc-200 pt-2 text-[11px] text-zinc-500">
                {msg.meta.tool_used && (
                  <span className="inline-flex items-center gap-1 rounded border border-zinc-200 bg-white px-1.5 py-0.5 font-mono text-zinc-700">
                    {msg.meta.tool_used === "search_sop_rag" ? (
                      <FileText className="h-3 w-3" />
                    ) : msg.meta.tool_used === "get_product_stock" ? (
                      <Database className="h-3 w-3" />
                    ) : (
                      <Wrench className="h-3 w-3" />
                    )}
                    {msg.meta.tool_used}
                  </span>
                )}
                {msg.meta.citations.map((src) => (
                  <button
                    key={src}
                    type="button"
                    onClick={() => onOpenSop(src)}
                    className="inline-flex items-center gap-1 rounded border border-zinc-300 bg-white px-1.5 py-0.5 font-mono text-zinc-800 transition-colors hover:border-zinc-900 hover:bg-zinc-900 hover:text-white"
                    title={`Open ${src}`}
                  >
                    <ExternalLink className="h-2.5 w-2.5" />
                    {src}
                  </button>
                ))}
                <span className="ml-auto tabular-nums">
                  {msg.meta.latency_ms} ms
                </span>
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div className="mr-4 rounded-lg border border-zinc-200 bg-zinc-50 px-3 py-2 text-xs text-zinc-500">
            Routing query...
          </div>
        )}

        {errorMsg && (
          <div className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
            {errorMsg}
          </div>
        )}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          void sendQuestion(input);
        }}
        className="flex gap-2 border-t border-zinc-200 p-3"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about stock, orders, or SOP..."
          className="flex-1 rounded-md border border-zinc-300 px-3 py-2 text-sm text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-900 focus:outline-none"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="inline-flex items-center justify-center rounded-md bg-zinc-900 px-3 py-2 text-white transition-colors hover:bg-zinc-800 disabled:opacity-50"
          aria-label="Send message"
        >
          <Send className="h-4 w-4" />
        </button>
      </form>
    </div>
  );
}
