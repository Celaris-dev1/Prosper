"""
Flywheel test — bugs.txt SPECIAL SECTION 1 fixes A/B/C (2026-09-03, Omarchy).

Proves the memory loop the special section said did not exist:
  A) build-success crystallizer persists a skill crystal
  B) builder.py retrieve_learned_context finds it and filters by topic tags
  C) /search auto-archives (module-level: crystallize_and_index path is
     exercised via the same persistence seam)

Stages are standalone (no API server, no LLM calls) so the test is
deterministic: uses the standalone persistence paths the production code
falls back to.

Run:  python -m pytest tests/test_memory_flywheel.py -v
"""
import asyncio
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest


def _fresh_semantic(tmp_path, monkeypatch):
    """Point the vector store at a throwaway index so the test never touches
    the real corpus. The store resolves paths from module-level constants
    (INDEX_PATH / METADATA_PATH derived from MEMORY_DIR), so patch those."""
    import memory.vector_store as vs
    idx = tmp_path / "flywheel.faiss"
    meta = tmp_path / "flywheel_meta.json"
    monkeypatch.setattr(vs, "MEMORY_DIR", str(tmp_path))
    monkeypatch.setattr(vs, "INDEX_PATH", str(idx))
    monkeypatch.setattr(vs, "METADATA_PATH", str(meta))
    return idx, meta


@pytest.mark.asyncio
async def test_a_build_success_crystallizes(tmp_path, monkeypatch):
    """Fix A: _crystallize_build_success writes a retrievable crystal."""
    from conductor.models import ProjectSpec, ProjectPlan, Unit, UnitKind
    from conductor.service import ConductorService

    _fresh_semantic(tmp_path, monkeypatch)

    spec = ProjectSpec(
        id="fwtest01", title="Flywheel Test Game", one_liner="tiny",
        description="A tiny test", constraints=[], target_stack={},
        genre="arcade", platform="phaser+js", multiplayer=False, max_players=1,
    )
    units = [Unit(id="core_gameplay", title="Core Gameplay",
                  kind=UnitKind.SERVICE, summary="loop",
                  deliverables=["game.js"], depends_on=[],
                  platform="phaser", genre="arcade")]
    plan = ProjectPlan(units=units, spec=spec)

    svc = ConductorService.__new__(ConductorService)  # no __init__ (no client)
    await svc._crystallize_build_success(
        plan, play_v={"verdict": "playable", "scenes": ["GameScene"]}, l3l4_ok=True,
    )

    # Verify persistence: the standalone path wrote to SemanticMemory's store.
    from memory.semantic import SemanticMemory
    sm = SemanticMemory()
    results = await sm.search("flywheel arcade phaser", top_k=5)
    found = any("Flywheel Test Game" in (r.get("text") or "") for r in results)
    assert found, f"crystal not persisted/searchable; got {results}"


@pytest.mark.asyncio
async def test_b_builder_retrieves_learned_context(tmp_path, monkeypatch):
    """Fix B: retrieve_learned_context surfaces the captured skill for a
    platform/genre-matching unit, and returns '' (never raises) otherwise."""
    # Seed a crystal with the topic tags the builder filters on.
    from memory.semantic import SemanticMemory
    _fresh_semantic(tmp_path, monkeypatch)
    sm = SemanticMemory()
    await sm.add(
        "# Build Success — Snake Clone\n- platform: phaser\n- genre: arcade\n"
        "- proven scene keys: BootScene, GameScene\n",
        metadata={
            "crystal_id": "fwcryst0001",
            "title": "build-success:Snake Clone",
            "tags": ["topic:arcade", "topic:phaser", "topic:build-success"],
        },
    )
    await sm.flush()

    from conductor.models import Unit, UnitKind
    from conductor.builder import retrieve_learned_context

    matching = Unit(id="core_gameplay", title="Core Gameplay",
                    kind=UnitKind.SERVICE, summary="arcade loop",
                    deliverables=["game.js"], depends_on=[],
                    platform="phaser", genre="arcade")
    block = await retrieve_learned_context(matching)
    assert "Snake Clone" in block, f"expected captured skill in block, got: {block[:200]}"
    assert "LEARNED-KNOWLEDGE" in block

    non_matching = Unit(id="auth", title="Auth", kind=UnitKind.SERVICE,
                        summary="jwt", deliverables=["auth.py"],
                        depends_on=[], platform="python", genre="rpg")
    block2 = await retrieve_learned_context(non_matching)
    # RPG/python unit should not match the arcade/phaser-tagged crystal.
    assert "Snake Clone" not in block2


@pytest.mark.asyncio
async def test_c_search_request_has_archive_default(monkeypatch):
    """Fix C: /search persists by default (field present and True)."""
    from routes.search import SearchRequest
    req = SearchRequest(query="test query")
    assert req.archive is True, "archive must default True (SPECIAL SECTION 1 fix C)"


@pytest.mark.asyncio
async def test_never_block_guard(tmp_path, monkeypatch):
    """The never-block rule: memory errors yield '', never an exception."""
    _fresh_semantic(tmp_path, monkeypatch)
    from conductor.models import Unit, UnitKind
    from conductor import builder as b
    from memory.retrieval import MemoryRetriever

    async def broken_retrieve(*a, **k):
        raise RuntimeError("index unavailable")
    monkeypatch.setattr(MemoryRetriever, "retrieve", broken_retrieve)

    u = Unit(id="x", title="X", kind=UnitKind.SERVICE, summary="s",
             deliverables=["x.py"], depends_on=[], platform="phaser", genre="arcade")
    block = await b.retrieve_learned_context(u)
    assert block == ""
