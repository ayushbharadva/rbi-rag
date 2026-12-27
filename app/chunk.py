"""Cuts a document into chunks (small pieces) that can be searched.

Three styles, so that we can measure which one works best:
  fixed        windows of the same size, ignoring the structure (the common default)
  para         along paragraph borders, never mixing two paragraphs
  para_label   the same, plus a label that says which rule and institution it belongs to
"""

import hashlib
import re
from dataclasses import dataclass

from app.parse import Document, Paragraph

FIXED_SIZE, FIXED_OVERLAP = 2000, 200  # characters; about 500 and 50 tokens
PARA_MAX = 1500

STYLES = ("fixed", "para", "para_label")


@dataclass
class Chunk:
    ordinal: int
    chapter: str
    heading: str
    paras: list[str]
    text: str
    search_text: str

    @property
    def hash(self) -> str:
        return hashlib.sha256(self.search_text.encode()).hexdigest()


def with_heading(p: Paragraph) -> str:
    return p.text if not p.heading or p.lines[0].startswith(p.heading) else f"{p.heading}\n{p.text}"


def fixed(doc: Document) -> list[Chunk]:
    text, starts, chapter = "", [], ""
    for p in doc.paragraphs:
        starts.append((len(text), p))
        if p.chapter != chapter:
            chapter = p.chapter
            text += f"{chapter}\n"
        text += f"{p.number}. {with_heading(p)}\n"
    chunks, at = [], 0
    while at < len(text):
        end = min(at + FIXED_SIZE, len(text))
        if end < len(text):
            end = text.rfind(" ", at, end) + 1 or end  # do not cut a word in half
        inside = [p for i, (s, p) in enumerate(starts)
                  if s < end and (starts[i + 1][0] if i + 1 < len(starts) else len(text)) > at]
        piece = text[at:end].strip()
        if piece:
            chunks.append(Chunk(len(chunks), inside[0].chapter, inside[0].heading,
                                [p.number for p in inside], piece, piece))
        if end == len(text):
            break
        at = end - FIXED_OVERLAP
    return chunks


def pieces(p: Paragraph) -> list[str]:
    """Splits one long paragraph between its lines, or between sentences if a line is too long."""
    lines = []
    for line in with_heading(p).split("\n"):
        lines += re.split(r"(?<=[.;:])\s+(?=[A-Z(“])", line) if len(line) > PARA_MAX else [line]
    out, now = [], ""
    for line in lines:
        if now and len(now) + len(line) > PARA_MAX:
            out.append(now)
            now = ""
        now = f"{now}\n{line}" if now else line
    return out + [now] if now else out


def by_paragraph(doc: Document, about: str = "") -> list[Chunk]:
    chunks = []
    for p in doc.paragraphs:
        for piece in pieces(p):
            search_text = piece
            if about:
                place = " | ".join(x for x in (p.chapter, f"para {p.number}", p.heading) if x)
                search_text = f"{about} | {place}\n{piece}"
            chunks.append(Chunk(len(chunks), p.chapter, p.heading, [p.number], piece, search_text))
    return chunks


def cut(doc: Document, style: str, short: str, applies_to: str) -> list[Chunk]:
    if style == "fixed":
        return fixed(doc)
    if style == "para":
        return by_paragraph(doc)
    if style == "para_label":
        return by_paragraph(doc, about=f"RBI {short} for {applies_to}")
    raise ValueError(f"Unknown chunk style: {style}")
