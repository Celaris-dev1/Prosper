"""
core/gdd_chunking.py
=====================
CC2-7: Gemma Chunking for /upload-gdd

Intelligent GDD chunking that:
- Splits on section boundaries (headers, double newlines) not mid-sentence
- Each chunk tagged with section name for smarter /search retrieval
- Max 8,000 tokens per chunk, min 500 tokens
- Store chunk order so conductor can retrieve in sequence
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class GDDChunk:
    """A single chunk of the GDD with metadata."""
    content: str
    section_name: str
    chunk_index: int
    token_count: int
    start_char: int
    end_char: int
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        return {
            "content": self.content,
            "section_name": self.section_name,
            "chunk_index": self.chunk_index,
            "token_count": self.token_count,
            "start_char": self.start_char,
            "end_char": self.end_char,
            "tags": self.tags,
        }


@dataclass
class ChunkedGDD:
    """Complete chunked GDD with all chunks and metadata."""
    gdd_id: str
    filename: str
    total_chunks: int
    chunks: List[GDDChunk] = field(default_factory=list)
    sections: Dict[str, List[int]] = field(default_factory=dict)  # section -> [chunk indices]
    chunk_order: List[str] = field(default_factory=list)  # ordered list of section names

    def get_chunk(self, index: int) -> Optional[GDDChunk]:
        return self.chunks[index] if 0 <= index < len(self.chunks) else None

    def get_chunks_by_section(self, section: str) -> List[GDDChunk]:
        indices = self.sections.get(section, [])
        return [self.chunks[i] for i in indices if i < len(self.chunks)]

    def get_chunks_for_service(self, service_name: str, spec: Optional[dict] = None) -> List[GDDChunk]:
        """
        Get relevant chunks for a specific service based on its responsibilities.

        Args:
            service_name: Name of the service (e.g., "combat", "movement")
            spec: Optional GDDBuildSpec with service responsibilities

        Returns:
            List of GDDChunk objects relevant to this service
        """
        service_lower = service_name.lower()
        relevant_chunks = []

        # Keyword mapping: service name -> section keywords
        keyword_mapping = {
            "combat": ["combat", "battle", "damage", "weapon", "attack", "defense", "fight"],
            "movement": ["movement", "travel", "navigation", "speed", "warp", "jump", "position"],
            "economy": ["economy", "currency", "cost", "price", "trade", "market", "resource"],
            "nation": ["nation", "faction", "politics", "diplomacy", "alliance", "war", "peace"],
            "player": ["player", "character", "user", "account", "inventory", "stats"],
            "world": ["world", "map", "universe", "galaxy", "system", "planet", "star"],
            "ship": ["ship", "vessel", "fleet", "class", "hull", "shield", "armor"],
            "game": ["game", "core", "main", "loop", "tick", "state"],
            "auth": ["auth", "authentication", "login", "session", "security"],
            "database": ["database", "storage", "persistence", "save", "load"],
            "network": ["network", "multiplayer", "connection", "sync", "websocket"],
        }

        keywords = keyword_mapping.get(service_lower, [])

        for chunk in self.chunks:
            content_lower = chunk.content.lower()
            section_lower = chunk.section_name.lower()

            # Check if chunk matches any keyword
            if any(kw in section_lower or kw in content_lower for kw in keywords):
                relevant_chunks.append(chunk)

        # If no chunks found by keyword, return chunks with similar section names
        if not relevant_chunks:
            for chunk in self.chunks:
                if any(kw in chunk.section_name.lower() for kw in keywords):
                    relevant_chunks.append(chunk)

        # If still no chunks, return first few chunks as fallback
        if not relevant_chunks and self.chunks:
            relevant_chunks = self.chunks[:3]

        return relevant_chunks

    def get_context_for_service(self, service_name: str, spec: Optional[dict] = None) -> str:
        """
        Get concatenated context string for a service from relevant chunks.

        Args:
            service_name: Name of the service
            spec: Optional GDDBuildSpec

        Returns:
            Single string with all relevant GDD content for this service
        """
        chunks = self.get_chunks_for_service(service_name, spec)
        return "\n\n".join(c.content for c in chunks)

    def to_dict(self) -> Dict:
        return {
            "gdd_id": self.gdd_id,
            "filename": self.filename,
            "total_chunks": self.total_chunks,
            "chunks": [c.to_dict() for c in self.chunks],
            "sections": {k: v for k, v in self.sections.items()},
            "chunk_order": self.chunk_order,
        }


def count_tokens(text: str) -> int:
    """Simple token counter: approximate tokens by splitting on whitespace and punctuation."""
    # Split on whitespace and common punctuation
    tokens = re.split(r'[\s.,;:!?()\[\]{}"\']+', text)
    # Filter out empty strings
    tokens = [t for t in tokens if t.strip()]
    return len(tokens)


def chunk_gdd_text(
    text: str,
    filename: str = "gdd.txt",
    gdd_id: str = "",
    max_tokens: int = 8000,
    min_tokens: int = 500
) -> ChunkedGDD:
    """
    CC2-7: Intelligently chunk a GDD text.

    Splits on section boundaries (headers, double newlines) not mid-sentence.
    Each chunk is tagged with section name for smarter /search retrieval.
    Max 8,000 tokens per chunk, min 500 tokens.

    Args:
        text: The full GDD text to chunk
        filename: Original filename
        gdd_id: Unique identifier for this GDD
        max_tokens: Maximum tokens per chunk (default: 8000)
        min_tokens: Minimum tokens per chunk (default: 500)

    Returns:
        ChunkedGDD with all chunks and metadata
    """
    chunks: List[GDDChunk] = []
    sections: Dict[str, List[int]] = {}
    chunk_order: List[str] = []
    current_chunk: List[Tuple[str, str]] = []  # (section_name, content)
    current_token_count = 0
    chunk_index = 0
    char_pos = 0

    # Split text into sections
    # Pattern: match headers (##, ###, etc.) or split on double newlines
    lines = text.split('\n')

    current_section = "Introduction"
    section_start = 0

    for i, line in enumerate(lines):
        line_stripped = line.strip()

        # Check for markdown headers
        header_match = re.match(r'^#{1,6}\s+(.+)$', line_stripped)
        if header_match:
            # Found a new section - finalize current chunk if needed
            section_name = header_match.group(1).strip()

            # If we have content in current_chunk, check if we should start a new chunk
            if current_chunk:
                # Check if adding this section would exceed max tokens
                section_tokens = count_tokens(line)
                if current_token_count + section_tokens > max_tokens:
                    # Finalize current chunk
                    _finalize_chunk(
                        chunks, current_chunk, current_section,
                        chunk_index, char_pos, sections, chunk_order
                    )
                    chunk_index += 1
                    current_chunk = []
                    current_token_count = 0
                    char_pos = i * 10  # Approximate

                # Add section header to current chunk
                current_chunk.append((section_name, line + '\n'))
                current_token_count += section_tokens
                current_section = section_name
                if section_name not in chunk_order:
                    chunk_order.append(section_name)
            else:
                current_section = section_name
                current_chunk.append((section_name, line + '\n'))
                current_token_count += count_tokens(line)
                if section_name not in chunk_order:
                    chunk_order.append(section_name)
        else:
            # Regular line
            line_tokens = count_tokens(line)

            if current_chunk:
                # Check if adding this line would exceed max tokens
                if current_token_count + line_tokens > max_tokens:
                    # Finalize current chunk
                    _finalize_chunk(
                        chunks, current_chunk, current_section,
                        chunk_index, char_pos, sections, chunk_order
                    )
                    chunk_index += 1
                    current_chunk = []
                    current_token_count = 0
                    char_pos = i * 10

                current_chunk.append((current_section, line + '\n'))
                current_token_count += line_tokens
            else:
                current_chunk.append((current_section, line + '\n'))
                current_token_count += line_tokens
                if current_section not in chunk_order:
                    chunk_order.append(current_section)

    # Finalize the last chunk
    if current_chunk:
        _finalize_chunk(
            chunks, current_chunk, current_section,
            chunk_index, char_pos, sections, chunk_order
        )

    # Merge chunks that are too small
    chunks = _merge_small_chunks(chunks, min_tokens)

    # Rebuild sections and chunk_order after merging
    sections = {}
    chunk_order = []
    for idx, chunk in enumerate(chunks):
        if chunk.section_name not in sections:
            sections[chunk.section_name] = []
            chunk_order.append(chunk.section_name)
        sections[chunk.section_name].append(idx)

    return ChunkedGDD(
        gdd_id=gdd_id,
        filename=filename,
        total_chunks=len(chunks),
        chunks=chunks,
        sections=sections,
        chunk_order=chunk_order,
    )


def _finalize_chunk(
    chunks: List[GDDChunk],
    current_chunk: List[Tuple[str, str]],
    section_name: str,
    chunk_index: int,
    start_char: int,
    sections: Dict[str, List[int]],
    chunk_order: List[str]
):
    """Create a finalized chunk from accumulated content."""
    content = ''.join(c[1] for c in current_chunk)
    token_count = count_tokens(content)
    end_char = start_char + len(content)

    chunk = GDDChunk(
        content=content,
        section_name=section_name,
        chunk_index=chunk_index,
        token_count=token_count,
        start_char=start_char,
        end_char=end_char,
        tags=[section_name.lower()]
    )
    chunks.append(chunk)

    if section_name not in sections:
        sections[section_name] = []
    sections[section_name].append(chunk_index)

    if section_name not in chunk_order:
        chunk_order.append(section_name)


def _merge_small_chunks(chunks: List[GDDChunk], min_tokens: int) -> List[GDDChunk]:
    """Merge chunks that are smaller than min_tokens with adjacent chunks."""
    if not chunks:
        return chunks

    merged: List[GDDChunk] = []
    i = 0

    while i < len(chunks):
        current = chunks[i]

        # If chunk is large enough, add it
        if current.token_count >= min_tokens:
            merged.append(current)
            i += 1
            continue

        # Find next chunk to merge with
        j = i + 1
        while j < len(chunks) and len(merged) + (j - i) < len(chunks):
            # Check if merging would exceed max tokens (approx 2x max)
            total_tokens = sum(chunks[k].token_count for k in range(i, j + 1))
            if total_tokens > 16000:  # 2x max_tokens
                break

            # Check if combined would be large enough
            if total_tokens >= min_tokens:
                # Merge chunks from i to j
                first = chunks[i]
                last = chunks[j]
                merged_content = ''.join(chunks[k].content for k in range(i, j + 1))

                new_chunk = GDDChunk(
                    content=merged_content,
                    section_name=first.section_name + "_and_more",
                    chunk_index=first.chunk_index,
                    token_count=total_tokens,
                    start_char=first.start_char,
                    end_char=last.end_char,
                    tags=list(set(
                        tag for chunk in chunks[i:j+1]
                        for tag in chunk.tags
                    ))
                )
                merged.append(new_chunk)
                i = j + 1
                break

            j += 1
        else:
            # Couldn't merge enough, just add the small chunk
            merged.append(current)
            i += 1

    return merged if merged else chunks


def get_service_context(
    gdd_text: str,
    service_name: str,
    spec: Optional[dict] = None,
    filename: str = "gdd.txt",
    gdd_id: str = ""
) -> str:
    """
    Convenience function: chunk a GDD and get context for a specific service.

    Args:
        gdd_text: Full GDD text
        service_name: Name of the service
        spec: Optional GDDBuildSpec
        filename: Original filename
        gdd_id: Unique identifier

    Returns:
        String with all relevant GDD content for this service
    """
    chunked = chunk_gdd_text(gdd_text, filename, gdd_id)
    return chunked.get_context_for_service(service_name, spec)


def get_all_service_contexts(
    gdd_text: str,
    service_names: List[str],
    filename: str = "gdd.txt",
    gdd_id: str = ""
) -> Dict[str, str]:
    """
    Get context for multiple services from a GDD.

    Args:
        gdd_text: Full GDD text
        service_names: List of service names
        filename: Original filename
        gdd_id: Unique identifier

    Returns:
        Dict mapping service names to their GDD context strings
    """
    chunked = chunk_gdd_text(gdd_text, filename, gdd_id)
    return {
        svc: chunked.get_context_for_service(svc)
        for svc in service_names
    }


# ── Test / Example ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Example GDD text
    example_gdd = """
# Celaris Game Design Document

## Overview
Celaris is a massive multiplayer online strategy game set in a persistent galaxy.

## Combat System

### Damage Types
- Kinetic: High damage to hull, reduced by armor
- Energy: High damage to shields, reduced by hull
- Explosive: Equal damage to all, no reduction

### Combat Formulas
- Damage = Base * Modifier
- Hit Chance = Accuracy - Evasion

## Movement System

### Warp Travel
Players can travel between systems using warp gates.
- Warp Speed: Determines travel time
- Warp Cooldown: Time between jumps

### Navigation
- Galactic Map: Shows all discovered systems
- System Map: Shows planets and stations

## Economy System

### Currency
- Credits: Basic currency
- Resources: Materials for construction
- Blueprints: Used for ship building

### Trading
Players can trade with each other and with NPC stations.
"""

    chunked = chunk_gdd_text(example_gdd, "celaris.md", "celaris-123")

    print(f"Total chunks: {chunked.total_chunks}")
    print(f"Sections: {chunked.chunk_order}")
    print(f"\\nChunks:")
    for chunk in chunked.chunks:
        print(f"  Chunk {chunk.chunk_index}: {chunk.section_name} ({chunk.token_count} tokens)")

    print(f"\\nCombat service context:")
    combat_context = chunked.get_context_for_service("combat")
    print(combat_context[:200] + "...")

    print(f"\\nMovement service context:")
    movement_context = chunked.get_context_for_service("movement")
    print(movement_context[:200] + "...")
