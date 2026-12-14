"use client";

import { useEffect, useState } from "react";
import { BookOpen, FileText, X } from "lucide-react";
import { fetchSops, type SopDocOut } from "../lib/api";

interface SopDrawerProps {
  open: boolean;
  initialFilename: string | null;
  onClose: () => void;
}

function renderInlineFormatting(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return (
        <strong key={idx} className="font-semibold text-zinc-900">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith("`") && part.endsWith("`")) {
      return (
        <code
          key={idx}
          className="rounded border border-zinc-200 bg-zinc-100 px-1 py-0.5 font-mono text-xs text-zinc-800"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    return <span key={idx}>{part}</span>;
  });
}

function renderMarkdownContent(content: string) {
  return content.split("\n").map((line, idx) => {
    const trimmed = line.trim();
    if (!trimmed) {
      return <div key={idx} className="h-2" />;
    }
    if (trimmed.startsWith("# ")) {
      return (
        <h3 key={idx} className="mb-2 text-base font-semibold text-zinc-900">
          {trimmed.slice(2)}
        </h3>
      );
    }
    if (trimmed.startsWith("## ")) {
      return (
        <h4
          key={idx}
          className="mt-4 mb-1.5 border-b border-zinc-100 pb-1 text-sm font-semibold text-zinc-800"
        >
          {trimmed.slice(3)}
        </h4>
      );
    }
    if (trimmed.startsWith("- ")) {
      return (
        <div key={idx} className="flex gap-2 pl-1 text-sm leading-relaxed text-zinc-700">
          <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-zinc-400" />
          <p>{renderInlineFormatting(trimmed.slice(2))}</p>
        </div>
      );
    }
    const numbered = trimmed.match(/^(\d+)\.\s+(.*)$/);
    if (numbered) {
      return (
        <div key={idx} className="flex gap-2 pl-1 text-sm leading-relaxed text-zinc-700">
          <span className="shrink-0 font-mono text-xs font-semibold text-zinc-500">
            {numbered[1]}.
          </span>
          <p>{renderInlineFormatting(numbered[2])}</p>
        </div>
      );
    }
    return (
      <p key={idx} className="text-sm leading-relaxed text-zinc-700">
        {renderInlineFormatting(trimmed)}
      </p>
    );
  });
}

export function SopDrawer({ open, initialFilename, onClose }: SopDrawerProps) {
  const [docs, setDocs] = useState<SopDocOut[]>([]);
  const [selectedFilename, setSelectedFilename] = useState<string | null>(
    initialFilename
  );
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setLoading(true);
    setErrorMsg(null);
    fetchSops()
      .then((data) => {
        setDocs(data);
        if (initialFilename && data.some((d) => d.filename === initialFilename)) {
          setSelectedFilename(initialFilename);
        } else if (data.length > 0) {
          setSelectedFilename((prev) => prev ?? data[0].filename);
        }
      })
      .catch((err) => {
        setErrorMsg(err instanceof Error ? err.message : "Failed to load SOP docs");
      })
      .finally(() => setLoading(false));
  }, [open, initialFilename]);

  if (!open) return null;

  const activeDoc =
    docs.find((d) => d.filename === selectedFilename) ?? docs[0] ?? null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-zinc-900/30">
      <div className="flex h-full w-full max-w-3xl flex-col border-l border-zinc-200 bg-white shadow-xl">
        <div className="flex items-center justify-between border-b border-zinc-200 px-5 py-3.5">
          <div className="flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-zinc-800" />
            <h2 className="text-sm font-semibold text-zinc-900">
              Warehouse SOP Reference Docs
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-md p-1 text-zinc-500 transition-colors hover:bg-zinc-100 hover:text-zinc-900"
            aria-label="Close SOP drawer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex flex-1 overflow-hidden">
          <aside className="w-56 shrink-0 overflow-y-auto border-r border-zinc-200 bg-zinc-50 p-3">
            <p className="mb-2 px-2 text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
              Documents ({docs.length})
            </p>
            <div className="space-y-1">
              {docs.map((doc) => {
                const isActive = activeDoc?.filename === doc.filename;
                return (
                  <button
                    key={doc.filename}
                    type="button"
                    onClick={() => setSelectedFilename(doc.filename)}
                    className={`flex w-full items-start gap-2 rounded-md px-2.5 py-2 text-left text-xs transition-colors ${
                      isActive
                        ? "bg-zinc-900 font-medium text-white"
                        : "text-zinc-700 hover:bg-zinc-200/60"
                    }`}
                  >
                    <FileText className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                    <span className="break-all font-mono text-[11px]">
                      {doc.filename}
                    </span>
                  </button>
                );
              })}
            </div>
          </aside>

          <div className="flex-1 overflow-y-auto p-6">
            {loading && (
              <p className="text-xs text-zinc-500">Loading SOP documents...</p>
            )}
            {errorMsg && (
              <div className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
                {errorMsg}
              </div>
            )}
            {!loading && activeDoc && (
              <div>
                <div className="mb-4 inline-flex items-center gap-1.5 rounded border border-zinc-200 bg-zinc-50 px-2 py-0.5 font-mono text-[11px] text-zinc-600">
                  <FileText className="h-3 w-3" />
                  data/sop/{activeDoc.filename}
                </div>
                <div className="space-y-1">
                  {renderMarkdownContent(activeDoc.content)}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
