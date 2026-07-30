"""
core/gdd_context.py
===================
Loads GDD chunks from the in-memory registry (routes/gdd_upload._gdd_registry)
and produces a prompt-context block that can be injected into LLM prompts.

Usage:
    from core.gdd_context import load_gdd_context

    ctx = load_gdd_context("some-gdd-id")
    prompt = ctx + "\\n\\n" + original_prompt
"""
from __future__ import annotations

from typing import Optional


def load_gdd_context(gdd_id: Optional[str]) -> str:
    """Return a formatted GDD-context block for LLM prompt injection.

    If gdd_id is falsy or the registry lookup fails, returns an empty string.
    """
    if not gdd_id:
        return ""

    try:
        from routes.gdd_upload import _gdd_registry
    except ImportError:
        return ""

    data = _gdd_registry.get(gdd_id)
    if not data:
        return ""

    chunks = data.get("chunks") or []
    if not chunks:
        return ""

    filename = data.get("filename", "unknown")
    lines: list[str] = []
    lines.append("")
    lines.append("=== UPLOADED GAME DESIGN DOCUMENT ===")
    lines.append(f"Source: {filename}  (gdd_id={gdd_id})")
    lines.append(f"Chunks: {len(chunks)}")
    lines.append("")

    for i, chunk in enumerate(chunks, 1):
        text = chunk.get("text", "").strip()
        heading = chunk.get("heading", f"Section {i}")
        lines.append(f"--- Chunk {i}: {heading} ---")
        lines.append(text)
        lines.append("")

    lines.append("=== END GDD ===")
    lines.append("")
    return "```\n" + "```\n".join(lines)