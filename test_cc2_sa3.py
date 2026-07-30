#!/usr/bin/env python3
"""
CC2-SA3: Vector & Graph Store Integrity Tests

Tests vector store and graph store integrity, fusion retrieval, and temporal ranking.
"""
import sys
import os
import asyncio
import time
import json
import tempfile
import shutil
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

# Add project path
sys.path.insert(0, '/home/prosper/Desktop/Prosper/artifacts/prosper-backend')

os.environ['PROSPER_MEMORY_DIR'] = '/home/prosper/Desktop/Prosper/test_results/memory_test'
os.environ['PROSPER_EMBED_MODEL'] = 'all-MiniLM-L6-v2'

from memory.vector_store import LocalVectorStore
from memory.graph_store import LocalGraphStore
from memory.hybrid import BM25Index, reciprocal_rank_fusion
from memory.retrieval import MemoryRetriever
from memory.scorer import MemoryScorer, score_entry, rank_entries
from memory.temporal_ranker import decay_score, is_stale, rerank as temporal_rerank
from core.embeddings import EMBED_DIM, aembed_batch, warmup

# Global test state
TEST_RESULTS = {}

def print_section(title):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}")

def log_result(test_name, status, details=""):
    TEST_RESULTS[test_name] = {"status": status, "details": details}
    icon = "✅" if status == "PASS" else "❌" if status == "FAIL" else "⚠️"
    print(f"{icon} {test_name}: {status}")
    if details:
        print(f"   Details: {details}")

# ============================================================================
# TEST 1: Vector Store - Embedding Dimensions
# ============================================================================
async def test_vector_dimensions():
    print_section("TEST 1: Vector Store - Embedding Dimensions")
    try:
        warmup()
        vs = LocalVectorStore(dimension=EMBED_DIM)

        # Check dimension matches
        actual_dim = vs.dimension
        expected_dim = EMBED_DIM

        if actual_dim == expected_dim:
            log_result("Vector dimensions correct", "PASS", f"Expected {expected_dim}d, got {actual_dim}d")
        else:
            log_result("Vector dimensions correct", "FAIL", f"Expected {expected_dim}d, got {actual_dim}d")

        # Test embedding generation
        vec = await aembed_batch(["test query"])
        if vec.shape[1] == EMBED_DIM:
            log_result("Embedding generation dimension", "PASS", f"Generated {vec.shape[1]}d vectors")
        else:
            log_result("Embedding generation dimension", "FAIL", f"Generated {vec.shape[1]}d vectors, expected {EMBED_DIM}")

        await vs.flush()

    except Exception as e:
        log_result("Vector dimensions correct", "FAIL", f"Exception: {e}")
        import traceback
        traceback.print_exc()

# ============================================================================
# TEST 2: Vector Store - Metadata Preservation
# ============================================================================
async def test_metadata_preservation():
    print_section("TEST 2: Vector Store - Metadata Preservation")
    try:
        # Clean test directory
        test_dir = '/home/prosper/Desktop/Prosper/test_results/memory_test_meta'
        if os.path.exists(test_dir):
            shutil.rmtree(test_dir)
        os.makedirs(test_dir, exist_ok=True)
        os.environ['PROSPER_MEMORY_DIR'] = test_dir

        vs = LocalVectorStore(dimension=EMBED_DIM)

        # Add 50 vectors with metadata
        test_data = []
        for i in range(50):
            crystal_id = f"crystal_{i:03d}"
            title = f"Test Document {i}"
            text = f"This is test document number {i} with some content about topic {i % 5}."
            extra_meta = {
                "created_at": datetime.now(timezone.utc).isoformat(),
                "tags": [f"tag{i%3}", f"category{i%4}"],
                "source": "test"
            }
            namespace = f"test:{i%3}"

            result = await vs.add_crystal(crystal_id, title, text, extra_meta, namespace)
            test_data.append({
                "crystal_id": crystal_id,
                "title": title,
                "namespace": namespace,
                "tags": extra_meta["tags"]
            })

        # Verify retrieval preserves metadata
        results = await vs.search_vectors("test document", top_k=50)

        metadata_preserved = 0
        for r in results:
            cid = r.get("crystal_id")
            if not cid:
                continue

            original = next((d for d in test_data if d["crystal_id"] == cid), None)
            if not original:
                continue

            checks = [
                ("crystal_id", r.get("crystal_id") == original["crystal_id"]),
                ("title", r.get("title") == original["title"]),
                ("namespace", r.get("namespace") == original["namespace"]),
                ("tags", r.get("tags") == original["tags"]),
                ("created_at", r.get("created_at") is not None),
                ("content_hash", r.get("content_hash") is not None),
            ]

            if all(c[1] for c in checks):
                metadata_preserved += 1
            else:
                failed = [c[0] for c in checks if not c[1]]
                print(f"   Missing metadata for {cid}: {failed}")

        if metadata_preserved == 50:
            log_result("Metadata preservation", "PASS", f"All 50 vectors preserved metadata")
        else:
            log_result("Metadata preservation", "FAIL", f"Only {metadata_preserved}/50 vectors preserved metadata")

        await vs.flush()
        shutil.rmtree(test_dir)

    except Exception as e:
        log_result("Metadata preservation", "FAIL", f"Exception: {e}")
        import traceback
        traceback.print_exc()

# ============================================================================
# TEST 3: Vector Store - 100 Concurrent Similarity Queries
# ============================================================================
async def test_concurrent_queries():
    print_section("TEST 3: Vector Store - 100 Concurrent Similarity Queries")
    try:
        test_dir = '/home/prosper/Desktop/Prosper/test_results/memory_test_concurrent'
        if os.path.exists(test_dir):
            shutil.rmtree(test_dir)
        os.makedirs(test_dir, exist_ok=True)
        os.environ['PROSPER_MEMORY_DIR'] = test_dir

        vs = LocalVectorStore(dimension=EMBED_DIM)

        # Add some test data first
        for i in range(100):
            await vs.add_crystal(f"crystal_{i}", f"Doc {i}", f"Content about topic {i % 10} with keywords")

        await vs.flush()

        # Run 100 concurrent queries
        async def run_query(query_id):
            start = time.perf_counter()
            try:
                results = await vs.search_vectors(f"topic {query_id % 10}", top_k=10)
                elapsed = time.perf_counter() - start
                return {"success": True, "latency": elapsed, "results": len(results)}
            except Exception as e:
                elapsed = time.perf_counter() - start
                return {"success": False, "latency": elapsed, "error": str(e)}

        tasks = [run_query(i) for i in range(100)]
        results = await asyncio.gather(*tasks)

        successes = sum(1 for r in results if r["success"])
        latencies = [r["latency"] for r in results if r["success"]]

        if latencies:
            p99 = sorted(latencies)[int(len(latencies) * 0.99)]
            avg_latency = sum(latencies) / len(latencies)
        else:
            p99 = 0
            avg_latency = 0

        if successes == 100:
            log_result("100 concurrent queries", "PASS", f"All 100 succeeded, avg latency: {avg_latency*1000:.1f}ms, p99: {p99*1000:.1f}ms")
        else:
            log_result("100 concurrent queries", "FAIL", f"Only {successes}/100 succeeded")

        await vs.flush()
        shutil.rmtree(test_dir)

    except Exception as e:
        log_result("100 concurrent queries", "FAIL", f"Exception: {e}")
        import traceback
        traceback.print_exc()

# ============================================================================
# TEST 4: Graph Store - Entity Nodes and Relation Edges
# ============================================================================
async def test_graph_entity_edges():
    print_section("TEST 4: Graph Store - Entity Nodes and Relation Edges")
    try:
        test_dir = '/home/prosper/Desktop/Prosper/test_results/memory_test_graph'
        if os.path.exists(test_dir):
            shutil.rmtree(test_dir)
        os.makedirs(test_dir, exist_ok=True)
        os.environ['PROSPER_MEMORY_DIR'] = test_dir

        gs = LocalGraphStore()

        # Simulate crystal formation - add entities and relations
        await gs.add_triplet("Phaser", "has_type", "Weapon", {"source_crystal_id": "crystal_001"})
        await gs.add_triplet("Phaser", "has_damage", "High", {"source_crystal_id": "crystal_001"})
        await gs.add_triplet("Phaser", "used_by", "Player", {"source_crystal_id": "crystal_001"})
        await gs.add_triplet("Phaser", "has_range", "Medium", {"source_crystal_id": "crystal_001"})

        # Related entities
        await gs.add_triplet("Player", "has_health", "100", {"source_crystal_id": "crystal_002"})
        await gs.add_triplet("Player", "has_inventory", "Phaser", {"source_crystal_id": "crystal_002"})
        await gs.add_triplet("Weapon", "category", "Ranged", {"source_crystal_id": "crystal_003"})
        await gs.add_triplet("Weapon", "subtype", "Energy", {"source_crystal_id": "crystal_003"})
        await gs.add_triplet("Energy", "type", "Plasma", {"source_crystal_id": "crystal_004"})

        await gs.flush()

        # Verify nodes exist
        nodes = list(gs.graph.nodes)
        edges = list(gs.graph.edges(data=True))

        expected_nodes = ["Phaser", "Weapon", "Player", "High", "Medium", "Ranged", "Energy", "Plasma"]
        found_nodes = [n for n in expected_nodes if n in nodes]

        if len(found_nodes) >= 7:
            log_result("Graph entity/edge creation", "PASS", f"Found {len(found_nodes)}/{len(expected_nodes)} expected nodes, {len(edges)} edges")
        else:
            log_result("Graph entity/edge creation", "FAIL", f"Found {len(found_nodes)}/{len(expected_nodes)} expected nodes")

        shutil.rmtree(test_dir)

    except Exception as e:
        log_result("Graph entity/edge creation", "FAIL", f"Exception: {e}")
        import traceback
        traceback.print_exc()

# ============================================================================
# TEST 5: Graph Store - Traversal Depth=1
# ============================================================================
async def test_graph_traversal_depth1():
    print_section("TEST 5: Graph Store - Traversal Depth=1")
    try:
        test_dir = '/home/prosper/Desktop/Prosper/test_results/memory_test_graph'
        if os.path.exists(test_dir):
            shutil.rmtree(test_dir)
        os.makedirs(test_dir, exist_ok=True)
        os.environ['PROSPER_MEMORY_DIR'] = test_dir

        gs = LocalGraphStore()

        # Build test graph
        await gs.add_triplet("Phaser", "has_type", "Weapon", {"source_crystal_id": "crystal_001"})
        await gs.add_triplet("Phaser", "has_damage", "High", {"source_crystal_id": "crystal_001"})
        await gs.add_triplet("Phaser", "used_by", "Player", {"source_crystal_id": "crystal_001"})
        await gs.add_triplet("Phaser", "has_range", "Medium", {"source_crystal_id": "crystal_001"})
        await gs.add_triplet("Player", "has_health", "100", {"source_crystal_id": "crystal_002"})
        await gs.add_triplet("Weapon", "category", "Ranged", {"source_crystal_id": "crystal_003"})

        await gs.flush()

        # Run depth=1 traversal from "Phaser"
        results = await gs.get_related("Phaser", depth=1)

        # Should find 4 direct connections (out) + any incoming
        expected_relations = {"has_type": "Weapon", "has_damage": "High", "used_by": "Player", "has_range": "Medium"}

        found = {}
        for r in results:
            rel = r.get("relationship")
            target = r.get("target")
            source = r.get("source")
            if source == "Phaser":
                found[rel] = target

        matches = 0
        for rel, target in expected_relations.items():
            if found.get(rel) == target:
                matches += 1

        if matches >= 4:
            log_result("Graph traversal depth=1", "PASS", f"Found {matches}/4 expected direct relations")
        else:
            log_result("Graph traversal depth=1", "FAIL", f"Found {matches}/4 expected direct relations")

        # Print details
        print(f"   Traversal results: {len(results)} relations found")
        for r in results[:8]:
            print(f"   {r['source']} --[{r['relationship']}]--> {r['target']}")

        shutil.rmtree(test_dir)

    except Exception as e:
        log_result("Graph traversal depth=1", "FAIL", f"Exception: {e}")
        import traceback
        traceback.print_exc()

# ============================================================================
# TEST 6: Graph Store - Traversal Depth=2
# ============================================================================
async def test_graph_traversal_depth2():
    print_section("TEST 6: Graph Store - Traversal Depth=2")
    try:
        test_dir = '/home/prosper/Desktop/Prosper/test_results/memory_test_graph'
        if os.path.exists(test_dir):
            shutil.rmtree(test_dir)
        os.makedirs(test_dir, exist_ok=True)
        os.environ['PROSPER_MEMORY_DIR'] = test_dir

        gs = LocalGraphStore()

        # Build test graph with depth 2 connections
        await gs.add_triplet("Phaser", "has_type", "Weapon", {"source_crystal_id": "crystal_001"})
        await gs.add_triplet("Phaser", "has_damage", "High", {"source_crystal_id": "crystal_001"})
        await gs.add_triplet("Phaser", "used_by", "Player", {"source_crystal_id": "crystal_001"})
        await gs.add_triplet("Weapon", "category", "Ranged", {"source_crystal_id": "crystal_003"})
        await gs.add_triplet("Weapon", "subtype", "Energy", {"source_crystal_id": "crystal_003"})
        await gs.add_triplet("Energy", "type", "Plasma", {"source_crystal_id": "crystal_004"})
        await gs.add_triplet("Player", "has_inventory", "Phaser", {"source_crystal_id": "crystal_002"})

        await gs.flush()

        # Run depth=2 traversal from "Phaser"
        results = await gs.get_related("Phaser", depth=2)

        # Depth 1: Weapon, High, Player, Medium
        # Depth 2: From Weapon -> Ranged, Energy; From Energy -> Plasma; From Player -> has_inventory->Phaser
        targets = set(r.get("target") for r in results)
        sources = set(r.get("source") for r in results)
        all_entities = targets | sources

        expected_depth2 = {"Ranged", "Energy", "Plasma"}
        found_depth2 = [e for e in expected_depth2 if e in all_entities]

        print(f"   All entities found: {sorted(all_entities)}")
        print(f"   Depth-2 expected: {expected_depth2}")
        print(f"   Depth-2 found: {found_depth2}")

        if len(found_depth2) >= 2:
            log_result("Graph traversal depth=2", "PASS", f"Found {len(found_depth2)}/3 depth-2 entities")
        else:
            log_result("Graph traversal depth=2", "FAIL", f"Found {len(found_depth2)}/3 depth-2 entities")

        shutil.rmtree(test_dir)

    except Exception as e:
        log_result("Graph traversal depth=2", "FAIL", f"Exception: {e}")
        import traceback
        traceback.print_exc()

# ============================================================================
# TEST 7: Fusion Retrieval - Combines 3 Signals
# ============================================================================
async def test_fusion_retrieval():
    print_section("TEST 7: Fusion Retrieval - Combines 3 Signals")
    try:
        test_dir = '/home/prosper/Desktop/Prosper/test_results/memory_test_fusion'
        if os.path.exists(test_dir):
            shutil.rmtree(test_dir)
        os.makedirs(test_dir, exist_ok=True)
        os.environ['PROSPER_MEMORY_DIR'] = test_dir

        # Create stores
        vs = LocalVectorStore(dimension=EMBED_DIM)
        gs = LocalGraphStore()

        # Add test data
        test_crystals = [
            ("crystal_001", "Phaser Weapon", "The Phaser is a high-damage energy weapon used by players in combat.", {"tags": ["weapon", "energy"]}),
            ("crystal_002", "Player Character", "The player character has 100 health and can carry weapons like the Phaser.", {"tags": ["player", "character"]}),
            ("crystal_003", "Weapon Types", "Weapons come in categories: Ranged, Melee, and Energy. The Phaser is an Energy weapon.", {"tags": ["weapon", "types"]}),
            ("crystal_004", "Energy Systems", "Energy weapons use plasma power cells. Plasma is a high-energy state of matter.", {"tags": ["energy", "plasma"]}),
            ("crystal_005", "Combat Mechanics", "Combat involves weapons, damage calculation, and player health management.", {"tags": ["combat", "mechanics"]}),
        ]

        for cid, title, text, meta in test_crystals:
            await vs.add_crystal(cid, title, text, meta, namespace="game")

        # Add graph relations
        await gs.add_triplet("Phaser", "has_type", "Weapon", {"source_crystal_id": "crystal_001"})
        await gs.add_triplet("Phaser", "used_by", "Player", {"source_crystal_id": "crystal_001"})
        await gs.add_triplet("Weapon", "category", "Ranged", {"source_crystal_id": "crystal_003"})
        await gs.add_triplet("Weapon", "subtype", "Energy", {"source_crystal_id": "crystal_003"})
        await gs.add_triplet("Energy", "type", "Plasma", {"source_crystal_id": "crystal_004"})
        await gs.add_triplet("Player", "has_health", "100", {"source_crystal_id": "crystal_002"})
        await gs.add_triplet("Player", "carries", "Phaser", {"source_crystal_id": "crystal_002"})

        await vs.flush()
        await gs.flush()

        # Create MemoryRetriever
        class MockWorking:
            pass

        retriever = MemoryRetriever(vs, gs, MockWorking())

        # Test fusion retrieval
        result = await retriever.retrieve(
            query="Phaser weapon energy",
            top_k=5,
            candidate_pool=20,
            use_graph=True,
            graph_depth=1,
            use_rerank=True,
            namespace="game",
            debug=True
        )

        # Verify it combines 3 signals
        crystals = result.get("crystals", [])
        graph_expansion = result.get("graph_expansion", [])
        debug = result.get("debug", {})

        has_vector = debug.get("vector_hits", 0) > 0
        has_bm25 = debug.get("bm25_hits", 0) > 0
        has_rerank = debug.get("rerank_used", False)
        has_graph = len(graph_expansion) > 0

        print(f"   Vector hits: {debug.get('vector_hits', 0)}")
        print(f"   BM25 hits: {debug.get('bm25_hits', 0)}")
        print(f"   Rerank used: {has_rerank}")
        print(f"   Graph expansion: {len(graph_expansion)} relations")
        print(f"   Crystals returned: {len(crystals)}")

        # Check scores present
        score_types = set()
        for c in crystals:
            scores = c.get("scores", {})
            for st in ["vector", "bm25", "fused", "rerank", "temporal"]:
                if scores.get(st) is not None:
                    score_types.add(st)

        print(f"   Score types found: {sorted(score_types)}")

        signals = sum([has_vector, has_bm25, has_rerank, has_graph])
        if signals >= 3:
            log_result("Fusion retrieval combines 3 signals", "PASS", f"Combines {signals} signals: vector={has_vector}, bm25={has_bm25}, rerank={has_rerank}, graph={has_graph}")
        else:
            log_result("Fusion retrieval combines 3 signals", "FAIL", f"Only {signals} signals: vector={has_vector}, bm25={has_bm25}, rerank={has_rerank}, graph={has_graph}")

        # Show sample result
        if crystals:
            sample = crystals[0]
            print(f"   Sample result: {sample.get('title', '')[:50]}...")
            print(f"   Scores: {sample.get('scores', {})}")

        shutil.rmtree(test_dir)

    except Exception as e:
        log_result("Fusion retrieval combines 3 signals", "FAIL", f"Exception: {e}")
        import traceback
        traceback.print_exc()

# ============================================================================
# TEST 8: Temporal Ranker - Ranks Newer Entries Higher
# ============================================================================
async def test_temporal_ranker():
    print_section("TEST 8: Temporal Ranker - Ranks Newer Entries Higher")
    try:
        # Create entries with known timestamps
        now = time.time()
        day = 86400

        # Old entry (100 days ago)
        old_entry = {
            "score": 0.9,
            "created_at": (now - 100 * day),
            "text": "Old document"
        }

        # New entry (1 day ago)
        new_entry = {
            "score": 0.9,
            "created_at": (now - 1 * day),
            "text": "New document"
        }

        # Very new entry (1 hour ago)
        very_new_entry = {
            "score": 0.9,
            "created_at": (now - 3600),
            "text": "Very new document"
        }

        # Entry with ISO timestamp
        iso_entry = {
            "score": 0.8,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "text": "ISO timestamp document"
        }

        entries = [old_entry, new_entry, very_new_entry, iso_entry]

        # Apply temporal rerank
        reranked = temporal_rerank(entries)

        # Check order - newer should rank higher
        print(f"   Original scores: {[e['score'] for e in entries]}")
        print(f"   Temporal scores: {[round(e.get('temporal_score', 0), 4) for e in reranked]}")
        print(f"   Stale flags: {[e.get('stale', False) for e in reranked]}")

        # Very new should be first (highest temporal_score)
        first = reranked[0]
        last = reranked[-1]

        very_new_score = first.get("temporal_score", 0)
        old_score = last.get("temporal_score", 0)

        if very_new_score > old_score:
            log_result("Temporal ranking works", "PASS", f"Newer entries ranked higher: new={very_new_score:.4f} > old={old_score:.4f}")
        else:
            log_result("Temporal ranking works", "FAIL", f"Newer not ranked higher: new={very_new_score:.4f} vs old={old_score:.4f}")

        # Test decay_score function directly
        base = 1.0
        decay_1d = decay_score(base, now - day)
        decay_100d = decay_score(base, now - 100 * day)
        decay_365d = decay_score(base, now - 365 * day)

        print(f"   Decay 1 day: {decay_1d:.4f}")
        print(f"   Decay 100 days: {decay_100d:.4f}")
        print(f"   Decay 365 days: {decay_365d:.4f}")

        if decay_1d > decay_100d > decay_365d:
            log_result("Decay function monotonic", "PASS", "Decay decreases with age")
        else:
            log_result("Decay function monotonic", "FAIL", "Decay not monotonic")

        # Test is_stale
        is_stale_100 = is_stale(now - 100 * day)
        is_stale_400 = is_stale(now - 400 * day)

        print(f"   Is stale 100 days: {is_stale_100}")
        print(f"   Is stale 400 days: {is_stale_400}")

        if not is_stale_100 and is_stale_400:
            log_result("Stale threshold works", "PASS", "Correctly identifies stale entries")
        else:
            log_result("Stale threshold works", "FAIL", "Stale threshold incorrect")

    except Exception as e:
        log_result("Temporal ranking works", "FAIL", f"Exception: {e}")
        import traceback
        traceback.print_exc()

# ============================================================================
# TEST 9: Scorer Integration with Temporal Ranking
# ============================================================================
async def test_scorer_integration():
    print_section("TEST 9: Scorer Integration with Temporal Ranking")
    try:
        now = time.time()
        day = 86400

        entries = [
            {"created_at_s": now - day, "last_accessed_s": now - 3600, "access_count": 50, "quality_hints": {"has_code": True, "has_examples": True, "source_count": 3, "verified": True, "char_count": 5000}},
            {"created_at_s": now - 30 * day, "last_accessed_s": now - 2 * day, "access_count": 10, "quality_hints": {"has_code": False, "has_examples": True, "source_count": 2, "verified": False, "char_count": 1000}},
            {"created_at_s": now - 200 * day, "last_accessed_s": now - 100 * day, "access_count": 2, "quality_hints": {"has_code": False, "has_examples": False, "source_count": 1, "verified": False, "char_count": 200}},
        ]

        relevances = [0.9, 0.7, 0.5]

        scorer = MemoryScorer()
        ranked = scorer.rank(entries, relevances, top_k=3)

        print(f"   Ranked results:")
        for r in ranked:
            s = r["score"]
            print(f"   Rank {r['rank']}: composite={s['composite']}, recency={s['recency']}, freq={s['frequency']}, quality={s['quality']}")

        # Check ordering - more recent + more accessed + better quality should rank higher
        scores = [r["score"]["composite"] for r in ranked]
        if scores == sorted(scores, reverse=True):
            log_result("Scorer integrates temporal ranking", "PASS", f"Scores properly ordered: {scores[0]:.4f} > {scores[1]:.4f} > {scores[2]:.4f}")
        else:
            log_result("Scorer integrates temporal ranking", "FAIL", f"Scores not ordered: {scores}")

        # Test weight validation
        s = score_entry(0.5, {})
        if "composite" in s.to_dict():
            log_result("Scorer weight validation", "PASS", f"Composite score present: {s.composite}")
        else:
            log_result("Scorer weight validation", "FAIL", "Composite score missing")

    except Exception as e:
        log_result("Scorer integrates temporal ranking", "FAIL", f"Exception: {e}")
        import traceback
        traceback.print_exc()

# ============================================================================
# MAIN
# ============================================================================
async def main():
    print("\n" + "="*70)
    print("  CC2-SA3: Vector & Graph Store Integrity Test Suite")
    print("="*70)

    # Run all tests
    await test_vector_dimensions()
    await test_metadata_preservation()
    await test_concurrent_queries()
    await test_graph_entity_edges()
    await test_graph_traversal_depth1()
    await test_graph_traversal_depth2()
    await test_fusion_retrieval()
    await test_temporal_ranker()
    await test_scorer_integration()

    # Summary
    print("\n" + "="*70)
    print("  TEST SUMMARY")
    print("="*70)

    passed = sum(1 for v in TEST_RESULTS.values() if v["status"] == "PASS")
    failed = sum(1 for v in TEST_RESULTS.values() if v["status"] == "FAIL")
    warned = sum(1 for v in TEST_RESULTS.values() if v["status"] == "WARN")
    total = len(TEST_RESULTS)

    for test_name, result in TEST_RESULTS.items():
        status = result["status"]
        icon = "✅" if status == "PASS" else "❌" if status == "FAIL" else "⚠️"
        print(f"{icon} {test_name}: {status}")

    print(f"\nTotal: {total}, Passed: {passed}, Failed: {failed}, Warnings: {warned}")

    # Evidence
    print("\n" + "="*70)
    print("  EVIDENCE")
    print("="*70)
    print(f"Embedding dim: {EMBED_DIM}")
    print(f"Test timestamp: {datetime.now().isoformat()}")

    # Critical findings
    print("\n" + "="*70)
    print("  CRITICAL FINDINGS")
    print("="*70)

    blockers = [(k, v) for k, v in TEST_RESULTS.items() if v["status"] == "FAIL"]
    warns = [(k, v) for k, v in TEST_RESULTS.items() if v["status"] == "WARN"]

    if blockers:
        for name, result in blockers:
            print(f"[BLOCKER] {name}: {result['details']}")
    else:
        print("[BLOCKER] None")

    if warns:
        for name, result in warns:
            print(f"[WARN] {name}: {result['details']}")
    else:
        print("[WARN] None")

    return 0 if failed == 0 else 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)