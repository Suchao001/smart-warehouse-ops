"""Markdown-aware loader and chunker for warehouse SOP documents."""

from dataclasses import dataclass
from pathlib import Path

DEFAULT_SOP_DIR = Path(__file__).resolve().parents[3] / "data" / "sop"


@dataclass(frozen=True)
class SopChunk:
    """Single semantic section extracted from an SOP markdown file."""

    chunk_id: str
    source_file: str
    section: str
    content: str


def split_markdown_by_heading(text: str, source_file: str) -> list[SopChunk]:
    """Split markdown text into chunks by level-2 headings (## ), keeping doc title."""
    lines = text.splitlines()
    doc_title = ""
    current_section = "Overview"
    buffer: list[str] = []
    chunks: list[SopChunk] = []

    def flush(index: int) -> None:
        body = "\n".join(buffer).strip()
        if not body:
            return
        prefix = f"{doc_title}\n" if doc_title and not body.startswith("# ") else ""
        chunks.append(
            SopChunk(
                chunk_id=f"{source_file}#{index}",
                source_file=source_file,
                section=current_section,
                content=f"{prefix}{body}".strip(),
            )
        )

    for line in lines:
        if line.startswith("# ") and not doc_title:
            doc_title = line.strip()
            buffer.append(line)
        elif line.startswith("## "):
            flush(len(chunks))
            current_section = line.removeprefix("## ").strip()
            buffer = [line]
        else:
            buffer.append(line)

    flush(len(chunks))
    return chunks


def load_sop_chunks(sop_dir: Path | None = None) -> list[SopChunk]:
    """Load and chunk all markdown SOP files in the target directory."""
    target_dir = sop_dir or DEFAULT_SOP_DIR
    all_chunks: list[SopChunk] = []
    for path in sorted(target_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        all_chunks.extend(split_markdown_by_heading(text, source_file=path.name))
    return all_chunks
