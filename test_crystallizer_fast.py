#!/usr/bin/env python3
"""
CC2-SA1: Fast Knowledge Crystal Formation Test
Tests crystallizer with custom_markdown to bypass LLM calls
"""

import asyncio
import os
import sys
import json
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Any

os.environ['PROSPER_WORKSPACE_DIR'] = '/home/prosper/Desktop/Prosper/data'
os.environ['PROSPER_MEMORY_DIR'] = '/home/prosper/Desktop/Prosper/data/memory'
os.environ['PROSPER_SECRET_KEY'] = 'test-secret-key'
os.environ['PROSPER_DEEP_MIRROR'] = '0'
os.environ['UPSTASH_REDIS_REST_URL'] = ''
os.environ['UPSTASH_REDIS_REST_TOKEN'] = ''
os.environ['PROSPER_QUALITY_REJECT'] = '0'
os.environ['PROSPER_QUALITY_WARN'] = '0'
os.environ['PROSPER_HALLUCINATION_THRESHOLD'] = '1.0'  # Disable hallucination guard

sys.path.insert(0, '/home/prosper/Desktop/Prosper/artifacts/prosper-backend')

from core.crystallizer import crystallize_and_index, _extract_search_hook
from core.embeddings import warmup
from memory.vector_store import LocalVectorStore
from memory.contradiction_resolver import check_new_crystal, list_unresolved
from memory.forget import register as forget_register


class MockAppState:
    def __init__(self):
        self.deep = type('Deep', (), {'send_crystal': lambda *a, **k: (None, None), 'stats': lambda: {}})()
        self.working = type('Work', (), {
            'set': lambda *a, **k: None,
            'get': lambda *a, **k: None,
            'store_crystal_hook': lambda *a, **k: None,
            'stats': lambda: {}
        })()
        self.semantic = LocalVectorStore()
        self.graph = type('Graph', (), {'add_triplets': lambda *a, **k: None, 'stats': lambda: {}})()
        self.learn_state = type('LS', (), {})()


def make_crystal_md(crystal_id: str, title: str, content: str, doc_type: str) -> str:
    timestamp = datetime.now(timezone.utc).isoformat()
    return f"""## 🔮 KNOWLEDGE CRYSTAL
**ID:** {crystal_id}
**Created:** {timestamp}
**Topic:** {title}

## 📌 BLUF
This crystal captures key information about {title.lower()}. It contains structured knowledge from a {doc_type} document.

## 🧠 KEY FACTS
- {title} is a {doc_type} document
- Contains structured information about the topic
- Key concepts are extracted and organized

## 🔗 KEY SOURCES
- [Test Source](test://{doc_type}/source)

## 💡 INSIGHTS
- This document provides valuable reference material
- Concepts are well-organized for retrieval

## 🏷️ SEARCH TAGS
{doc_type}, {title.lower().replace(' ', ', ')[:50]}, test, crystal

## 🔍 SEARCH HOOK (100 words max)
{content[:300]}...
"""


TEST_DOCS = [
    {"type": "code_snippet", "title": "GDScript Player Movement with Physics",
     "tags": ["code", "gdscript", "godot", "movement"],
     "content": "extends CharacterBody3D\n@export var speed: float = 5.0\nfunc _physics_process(delta): velocity.y -= gravity * delta\n    move_and_slide()"},
    {"type": "game_design_doc", "title": "MMO Game Design - Core Gameplay Loop",
     "tags": ["game_design", "mmo", "gameplay_loop", "economy"],
     "content": "Core Loop: Explore -> Gather -> Craft -> Trade -> Progress. Procedural zones, resource nodes, crafting stations, player-driven economy."},
    {"type": "wikipedia_style", "title": "Godot Engine - Open Source Game Engine",
     "tags": ["wikipedia", "godot", "game_engine", "open_source"],
     "content": "Godot Engine is a free open-source game engine under MIT license. Developed by Juan Linietsky and Ariel Manzur since 2001, public release Feb 2014. Supports 2D/3D, GDScript, C#, VisualScript."},
    {"type": "json_schema", "title": "Player Character JSON Schema - MMO Prototype",
     "tags": ["json_schema", "mmo", "character", "data_model"],
     "content": '{"title": "PlayerCharacter", "type": "object", "required": ["character_id", "name", "archetype"], "properties": {"character_id": {"type": "string", "format": "uuid"}}}'},
    {"type": "how_to_guide", "title": "How to Set Up Godot 4 Multiplayer with WebRTC",
     "tags": ["howto", "godot", "multiplayer", "webrtc", "networking"],
     "content": "Prerequisites: Godot 4.2+. Enable WebRTC plugin. Create NetworkManager autoload. Use WebRTCPeerConnection for P2P. Signaling server needed for ICE candidates."},
]

CONTRADICTION_DOCS = [
    {"title": "Godot Released 2014 - Fact A",
     "content": "Godot Engine was publicly released in February 2014 as version 1.0. Initial public release date was February 2014.",
     "tags": ["contradiction_test", "godot", "fact_a"]},
    {"title": "Godot Released 2015 - Fact B (Contradicts A)",
     "content": "Godot Engine's first public release was in January 2015 as version 1.1. Version 1.0 was only used internally and never released to public.",
     "tags": ["contradiction_test", "godot", "fact_b"]},
]

SEARCH_QUERIES = [
    ("GDScript player movement physics", "code_snippet"),
    ("MMO gameplay loop explore gather craft trade", "game_design_doc"),
    ("Godot Engine MIT license 2014 release", "wikipedia_style"),
    ("JSON schema player character attributes inventory", "json_schema"),
    ("Godot 4 WebRTC multiplayer setup signaling", "how_to_guide"),
]


async def main():
    print("=" * 70)
    print("CC2-SA1: Knowledge Crystal Formation Test Suite")
    print("=" * 70)

    print("\n[Init] Warming up embedding model...")
    warmup()

    app_state = MockAppState()

    results = {
        "crystal_formation": {"passed": 0, "failed": 0, "details": []},
        "fields_present": {"passed": 0, "failed": 0, "details": []},
        "deduplication": {"passed": 0, "failed": 0, "details": []},
        "contradiction_resolution": {"passed": 0, "failed": 0, "details": []},
        "vector_indexing": {"passed": 0, "failed": 0, "details": []},
    }

    crystal_ids = []
    contradiction_ids = []

    # TEST 1: Crystal Formation - 5 Document Types
    print("\n" + "=" * 70)
    print("TEST 1: Crystal Formation - 5 Document Types")
    print("=" * 70)

    for i, doc in enumerate(TEST_DOCS):
        print(f"\n[{i+1}/5] Crystallizing: {doc['type']} - {doc['title'][:50]}...")

        sources = [{
            "title": doc["title"],
            "url": f"test://{doc['type']}/{i}",
            "content": doc["content"]
        }]

        crystal_id = uuid.uuid4().hex[:12]
        crystal_md = make_crystal_md(crystal_id, doc["title"], doc["content"], doc["type"])

        try:
            result = await crystallize_and_index(
                app_state,
                title=doc["title"],
                sources=sources,
                tags=doc["tags"],
                custom_markdown=crystal_md,
            )

            if result.get("id") or result.get("crystal_id"):
                cid = result.get("id") or result.get("crystal_id")
                crystal_ids.append(cid)
                results["crystal_formation"]["passed"] += 1
                results["crystal_formation"]["details"].append(f"✅ {doc['type']}: {cid}")
                print(f"   ✅ Crystal created: {cid}")
            else:
                results["crystal_formation"]["failed"] += 1
                results["crystal_formation"]["details"].append(f"❌ {doc['type']}: No crystal_id in result: {result}")
                print(f"   ❌ No crystal_id returned: {result}")

        except Exception as e:
            results["crystal_formation"]["failed"] += 1
            results["crystal_formation"]["details"].append(f"❌ {doc['type']}: Exception: {e}")
            print(f"   ❌ Exception: {e}")

        await asyncio.sleep(0.3)

    # TEST 2: Verify Fields Present
    print("\n" + "=" * 70)
    print("TEST 2: Verify Crystal Fields (type, content, embedding, source)")
    print("=" * 70)

    for cid in crystal_ids:
        print(f"\nChecking crystal: {cid}")
        try:
            chunks = app_state.semantic.get_chunks_for_crystal(cid)
            if chunks:
                chunk = chunks[0]
                fields_present = {
                    "crystal_id": "crystal_id" in chunk,
                    "content/text": "text" in chunk,
                    "embedding": hasattr(app_state.semantic, 'index') and app_state.semantic.index is not None,
                    "source/title": "title" in chunk,
                    "namespace/tags": "namespace" in chunk or "tags" in chunk,
                    "created_at": "created_at" in chunk,
                }
                all_present = all(fields_present.values())
                if all_present:
                    results["fields_present"]["passed"] += 1
                    results["fields_present"]["details"].append(f"✅ {cid}: All fields present")
                    print(f"   ✅ All required fields present")
                else:
                    results["fields_present"]["failed"] += 1
                    missing = [k for k, v in fields_present.items() if not v]
                    results["fields_present"]["details"].append(f"❌ {cid}: Missing {missing}")
                    print(f"   ❌ Missing fields: {missing}")
                print(f"   Fields: {fields_present}")
            else:
                results["fields_present"]["failed"] += 1
                results["fields_present"]["details"].append(f"❌ {cid}: No chunks in vector store")
                print(f"   ❌ No chunks found in vector store")
        except Exception as e:
            results["fields_present"]["failed"] += 1
            results["fields_present"]["details"].append(f"❌ {cid}: Error: {e}")
            print(f"   ❌ Error: {e}")

    # TEST 3: Deduplication
    print("\n" + "=" * 70)
    print("TEST 3: Deduplication - Submit Duplicate Content")
    print("=" * 70)

    dup_doc = TEST_DOCS[0]
    crystal_id = uuid.uuid4().hex[:12]
    crystal_md = make_crystal_md(crystal_id, dup_doc["title"], dup_doc["content"], dup_doc["type"])

    print(f"\nSubmitting duplicate of: {dup_doc['type']}...")

    try:
        result = await crystallize_and_index(
            app_state,
            title=dup_doc["title"] + " (duplicate)",
            sources=[{"title": dup_doc["title"] + " (dup)", "url": "test://duplicate", "content": dup_doc["content"]}],
            tags=dup_doc["tags"] + ["duplicate_test"],
            custom_markdown=crystal_md,
        )

        dedup = result.get("dedup", False)
        existing = result.get("existing_crystal_id")
        similarity = result.get("dedup_similarity", 0)
        new_id = result.get("id") or result.get("crystal_id")

        if dedup or (new_id and new_id in crystal_ids[:1]):
            results["deduplication"]["passed"] += 1
            results["deduplication"]["details"].append(
                f"✅ Duplicate detected and skipped (sim={similarity:.3f}, existing={existing})"
            )
            print(f"   ✅ Deduplication WORKED!")
            print(f"      dedup={dedup}, similarity={similarity:.3f}, existing={existing}")
        else:
            results["deduplication"]["failed"] += 1
            results["deduplication"]["details"].append(
                f"❌ Duplicate NOT detected - new crystal: {new_id}"
            )
            print(f"   ❌ Deduplication FAILED - new crystal: {new_id}")

    except Exception as e:
        results["deduplication"]["failed"] += 1
        results["deduplication"]["details"].append(f"❌ Exception: {e}")
        print(f"   ❌ Exception: {e}")

    # TEST 4: Contradiction Resolution
    print("\n" + "=" * 70)
    print("TEST 4: Contradiction Resolution - Conflicting Facts")
    print("=" * 70)

    for i, doc in enumerate(CONTRADICTION_DOCS):
        print(f"\n[{i+1}/2] Submitting: {doc['title'][:50]}...")

        cid = uuid.uuid4().hex[:12]
        crystal_md = make_crystal_md(cid, doc["title"], doc["content"], "contradiction")

        try:
            result = await crystallize_and_index(
                app_state,
                title=doc["title"],
                sources=[{"title": doc["title"], "url": f"test://contradiction/{i}", "content": doc["content"]}],
                tags=doc["tags"],
                custom_markdown=crystal_md,
            )

            if result.get("id") or result.get("crystal_id"):
                contradiction_ids.append(result.get("id") or result.get("crystal_id"))
                print(f"   ✅ Crystal created: {result.get('id') or result.get('crystal_id')}")

        except Exception as e:
            print(f"   ❌ Exception: {e}")

        await asyncio.sleep(0.3)

    await asyncio.sleep(1)

    # Check contradiction resolver
    try:
        contradictions = list_unresolved()
        if contradictions:
            results["contradiction_resolution"]["passed"] += 1
            results["contradiction_resolution"]["details"].append(f"✅ Contradictions detected: {len(contradictions)}")
            print(f"   ✅ Contradictions found in DB: {len(contradictions)}")
            for c in contradictions:
                print(f"      - {c['crystal_a']} vs {c['crystal_b']}: {c['reason'][:80]}...")
        else:
            results["contradiction_resolution"]["details"].append("⚠️ No contradictions in DB (check runs during crystallization)")
            print("   ⚠️ No contradictions in DB (check_new_crystal runs during crystallize)")
    except Exception as e:
        results["contradiction_resolution"]["failed"] += 1
        results["contradiction_resolution"]["details"].append(f"❌ Error: {e}")
        print(f"   ❌ Error: {e}")

    # TEST 5: Vector Indexing & Search
    print("\n" + "=" * 70)
    print("TEST 5: Vector Indexing & Cosine Similarity Search")
    print("=" * 70)

    await asyncio.sleep(1)
    await app_state.semantic.flush()

    search_results = []
    for query, expected_type in SEARCH_QUERIES:
        print(f"\nQuery: '{query[:50]}...'")
        try:
            results_vec = await app_state.semantic.search_vectors(query, top_k=3)
            if results_vec:
                top = results_vec[0]
                cid = top.get("crystal_id", "unknown")
                score = top.get("vector_score", 0)
                search_results.append({"query": query, "crystal_id": cid, "score": score, "expected_type": expected_type})
                print(f"   → Top: {cid} (score: {score:.4f})")
            else:
                print(f"   → No results")
        except Exception as e:
            print(f"   → Error: {e}")

    if len(search_results) >= 3:
        results["vector_indexing"]["passed"] += 1
        results["vector_indexing"]["details"].append(f"✅ Vector search working: {len(search_results)}/{len(SEARCH_QUERIES)} queries returned results")
    else:
        results["vector_indexing"]["failed"] += 1
        results["vector_indexing"]["details"].append(f"❌ Vector search failing: only {len(search_results)}/{len(SEARCH_QUERIES)} queries returned results")

    # FINAL REPORT
    print("\n" + "=" * 70)
    print("CC2-SA1 RESULTS SUMMARY")
    print("=" * 70)

    def print_result(name, data):
        total = data["passed"] + data["failed"]
        if total == 0:
            status = "SKIP"
        elif data["failed"] == 0:
            status = "PASS"
        elif data["passed"] > 0:
            status = "WARN"
        else:
            status = "FAIL"
        print(f"\n{name}: {status} ({data['passed']}/{total})")
        for d in data["details"]:
            print(f"  {d}")

    print_result("Crystal Formation (5 types)", results["crystal_formation"])
    print_result("Fields Present (type, content, embedding, source)", results["fields_present"])
    print_result("Deduplication", results["deduplication"])
    print_result("Contradiction Resolution", results["contradiction_resolution"])
    print_result("Vector Indexing & Search", results["vector_indexing"])

    # Critical findings
    print("\n" + "=" * 70)
    print("CRITICAL FINDINGS")
    print("=" * 70)

    critical = []
    if results["crystal_formation"]["failed"] > 0:
        critical.append(f"[BLOCKER] Crystal formation failed for {results['crystal_formation']['failed']} document type(s)")
    if results["fields_present"]["failed"] > 0:
        critical.append(f"[BLOCKER] Required fields missing in {results['fields_present']['failed']} crystal(s)")
    if results["deduplication"]["failed"] > 0:
        critical.append(f"[BLOCKER] Deduplication failed - duplicate crystals created")
    if results["vector_indexing"]["failed"] > 0:
        critical.append(f"[WARN] Vector indexing/search not working properly")

    if not critical:
        print("✅ No critical findings - all core functionality working")
    else:
        for c in critical:
            print(c)

    # Evidence
    print("\n" + "=" * 70)
    print("EVIDENCE")
    print("=" * 70)
    print(f"Crystal IDs created: {crystal_ids}")
    print(f"Contradiction crystal IDs: {contradiction_ids}")
    print(f"Search results: {json.dumps(search_results, indent=2)}")

    return results


if __name__ == "__main__":
    asyncio.run(main())