"""Memory v0.1.0: the crystal list and single-crystal view the Memory page reads, and real vector retrieval (not zero vectors)."""
import asyncio

import pytest

import memory.vector_store as vs
from core import embeddings


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(vs, "MEMORY_DIR", str(tmp_path))
    monkeypatch.setattr(vs, "INDEX_PATH", str(tmp_path / "i.faiss"))
    monkeypatch.setattr(vs, "METADATA_PATH", str(tmp_path / "m.json"))
    return vs.LocalVectorStore()


def run(c):
    return asyncio.run(c)


def test_list_and_get_crystal(store):
    run(store.add_crystal("c1", "Runner spacing", "Obstacles in a runner need spacing that leaves time to react. " * 3, {"created_at": "2026-10-01T00:00:00"}, "topic:runner"))
    run(store.add_crystal("c2", "Tower defense", "Towers need range and a build cost that rises with upgrades. " * 3, {"created_at": "2026-10-02T00:00:00"}, "topic:td"))
    rows = run(store.list_all_crystals())
    assert [r["id"] for r in rows] == ["c2", "c1"]                         # newest first
    assert rows[1]["namespace"] == "topic:runner" and rows[1]["title"] == "Runner spacing"
    c = run(store.get_crystal("c1"))
    assert c["id"] == "c1" and "spacing" in c["text"]
    assert run(store.get_crystal("nope")) is None


def test_a_removed_crystal_leaves_the_list(store):
    run(store.add_crystal("c1", "A", "alpha beta gamma delta epsilon " * 4, {}, ""))
    run(store.remove_crystal("c1"))
    assert run(store.list_all_crystals()) == [] and run(store.get_crystal("c1")) is None


def test_stats_say_which_embedder_is_live(store):
    assert store.stats()["embedding_backend"] in ("sentence-transformers", "fastembed", "dummy")


@pytest.mark.skipif(embeddings.embedding_backend() == "dummy", reason="no embedding model installed: vector similarity cannot be tested")
def test_vector_search_finds_the_related_crystal_not_the_unrelated_one(store):
    run(store.add_crystal("run", "Runner", "A side scrolling runner needs obstacle spacing so the player has time to jump over spikes.", {}, ""))
    run(store.add_crystal("cook", "Cooking", "Simmer the tomato sauce for twenty minutes, then add basil and a pinch of salt.", {}, ""))
    hits = run(store.search_vectors("how far apart should hazards be in an endless jumping game", top_k=2))
    assert hits and hits[0]["crystal_id"] == "run"
    assert hits[0].get("vector_score", 0) > hits[-1].get("vector_score", 0) or len(hits) == 1
