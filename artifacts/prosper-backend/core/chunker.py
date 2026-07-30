"""
Prosper Text Chunker
Splits long text into overlapping, sentence-aware chunks for vector indexing,
and provides a cheap tokenizer for BM25 / hybrid retrieval.
"""

import re
from typing import Iterable

DEFAULT_CHUNK_CHARS   = 1024
DEFAULT_OVERLAP_CHARS = 128

_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")
_TOKEN_RE   = re.compile(r"[a-z0-9]+")


def chunk_text(
    text: str,
    chunk_chars: int = DEFAULT_CHUNK_CHARS,
    overlap_chars: int = DEFAULT_OVERLAP_CHARS,
) -> list[str]:
    """Sentence-aware sliding window chunker."""
    text = (text or "").strip()
    if not text:
        return []
    if len(text) <= chunk_chars:
        return [text]

    sentences = [s for s in _SENT_SPLIT.split(text) if s]
    chunks: list[str] = []
    buf = ""
    for sent in sentences:
        if len(buf) + len(sent) + 1 <= chunk_chars:
            buf = f"{buf} {sent}".strip() if buf else sent
            continue
        if buf:
            chunks.append(buf)
            buf = ""
        if len(sent) > chunk_chars:
            step = max(1, chunk_chars - overlap_chars)
            for i in range(0, len(sent), step):
                chunks.append(sent[i:i + chunk_chars])
        else:
            buf = sent
    if buf:
        chunks.append(buf)

    if overlap_chars > 0 and len(chunks) > 1:
        merged: list[str] = [chunks[0]]
        for prev, cur in zip(chunks, chunks[1:]):
            tail = prev[-overlap_chars:]
            merged.append(f"{tail} {cur}".strip())
        chunks = merged

    return chunks


def tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokenizer for BM25."""
    return _TOKEN_RE.findall((text or "").lower())
