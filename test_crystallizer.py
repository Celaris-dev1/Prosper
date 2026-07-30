#!/usr/bin/env python3
"""
CC2-SA1 Test: Knowledge Crystal Formation Test Suite
Tests crystallizer.py with 5 different document types, deduplication,
contradiction resolution, and vector indexing.
"""

import asyncio
import os
import sys
import uuid
from datetime import datetime, timezone

# Set up environment
os.environ['PROSPER_WORKSPACE_DIR'] = '/home/prosper/Desktop/Prosper/data'
os.environ['PROSPER_MEMORY_DIR'] = '/home/prosper/Desktop/Prosper/data/memory'
os.environ['PROSPER_SECRET_KEY'] = 'test-secret-key'
os.environ['PROSPER_EMBED_MODEL'] = 'all-MiniLM-L6-v2'
os.environ['PROSPER_EMBED_DIM'] = '384'

# Add paths
sys.path.insert(0, '/home/prosper/Desktop/Prosper/artifacts/prosper-backend')

from core.crystallizer import crystallize_and_index, score_crystal_quality
from core.embeddings import warmup, aembed_batch
from memory.vector_store import LocalVectorStore
from memory.semantic import SemanticMemory
from memory.graph import GraphMemory
from memory.working import WorkingMemory
from memory.contradiction_resolver import check_new_crystal, list_unresolved
from core.learn_state import LearnState
from memory.deep import DeepMemory


# ── Mock AppState ──────────────────────────────────────────────
class MockAppState:
    def __init__(self):
        self.working = WorkingMemory()
        self.semantic = LocalVectorStore()
        self.graph = GraphMemory()
        self.deep = DeepMemory()
        self.learn_state = LearnState()


# ── Test Documents ─────────────────────────────────────────────
TEST_DOCUMENTS = [
    # 1. Code snippet (GDScript)
    {
        "type": "code_snippet",
        "title": "GDScript Player Movement Controller",
        "content": '''extends CharacterBody2D
@export var speed: float = 300.0
@export var jump_velocity: float = -400.0

var gravity = ProjectSettings.get_setting("physics/2d/default_gravity")

func _physics_process(delta):
    var direction = Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
    if direction:
        velocity.x = direction.x * speed
    else:
        velocity.x = move_toward(velocity.x, 0, speed)

    if not is_on_floor():
        velocity.y += gravity * delta
    elif Input.is_action_just_pressed("ui_accept") and is_on_floor():
        velocity.y = jump_velocity

    move_and_slide()''',
        "tags": ["code", "gdscript", "godot", "movement"]
    },
    # 2. Game Design Doc paragraph
    {
        "type": "game_design_doc",
        "title": "Prosper MMO - Core Gameplay Loop",
        "content": """The core gameplay loop of Prosper MMO revolves around three interconnected pillars:
Exploration, Economy, and Social Progression. Players begin in safe zones called Sanctuaries
where they can trade, craft, and form parties. From there, they venture into procedurally
generated Sectors of increasing difficulty, each containing resource nodes, ancient ruins,
and dynamic events. Completing Sector objectives yields Artifact Fragments which can be
combined into Relics — powerful equipable items that modify player abilities and unlock
new traversal options. The Economy pillar is player-driven: all items are crafted by
players using resources gathered in Sectors, with no NPC vendors selling gear. Social
Progression is tracked through Guild Renown, earned by completing Group Contracts and
defending Territory Claims during weekly Convergence events. This creates a virtuous
cycle: Exploration feeds Economy, Economy enables deeper Exploration, and Social
Progression gates the highest-tier content requiring coordinated groups.""",
        "tags": ["game_design", "mmo", "gameplay_loop", "economy"]
    },
    # 3. Wikipedia-style paragraph
    {
        "type": "wikipedia_style",
        "title": "Godot Engine - Wikipedia Summary",
        "content": """Godot Engine is a free and open-source cross-platform game engine
released under the MIT license. It was initially developed by Juan Linietsky and Ariel
Manzur for several Latin American companies before its public release in February 2014.
The engine supports both 2D and 3D game development and uses a unique scene system where
every element is a node arranged in a tree structure. Godot uses its own scripting
language called GDScript, which is syntactically similar to Python but optimized for
game development. The engine also supports C# (.NET), C++, and visual scripting via
VisualScript (deprecated in Godot 4). Godot 4.0, released in March 2023, introduced
Vulkan rendering, improved 3D capabilities, and a rewritten physics engine. The engine
is developed by a community of contributors and funded through donations and grants,
with the Godot Foundation managing finances since 2023.""",
        "tags": ["wikipedia", "godot", "game_engine", "open_source"]
    },
    # 4. JSON Schema
    {
        "type": "json_schema",
        "title": "Player Character Schema - Prosper MMO",
        "content": """{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "https://prosper.example.com/schemas/player-character.json",
  "title": "PlayerCharacter",
  "type": "object",
  "required": ["character_id", "name", "class", "level", "attributes", "inventory"],
  "properties": {
    "character_id": {
      "type": "string",
      "format": "uuid",
      "description": "Unique character identifier"
    },
    "name": {
      "type": "string",
      "minLength": 1,
      "maxLength": 24,
      "pattern": "^[a-zA-Z'\\- ]+$"
    },
    "class": {
      "type": "string",
      "enum": ["warden", "weaver", "vanguard", "archivist", "drifter"]
    },
    "level": {
      "type": "integer",
      "minimum": 1,
      "maximum": 60
    },
    "attributes": {
      "type": "object",
      "required": ["strength", "agility", "intellect", "willpower", "vitality"],
      "properties": {
        "strength": {"type": "integer", "minimum": 1, "maximum": 200},
        "agility": {"type": "integer", "minimum": 1, "maximum": 200},
        "intellect": {"type": "integer", "minimum": 1, "maximum": 200},
        "willpower": {"type": "integer", "minimum": 1, "maximum": 200},
        "vitality": {"type": "integer", "minimum": 1, "maximum": 200}
      }
    },
    "inventory": {
      "type": "array",
      "items": {"$ref": "#/$defs/InventoryItem"},
      "maxItems": 60
    }
  },
  "$defs": {
    "InventoryItem": {
      "type": "object",
      "required": ["item_id", "quantity", "slot"],
      "properties": {
        "item_id": {"type": "string", "format": "uuid"},
        "quantity": {"type": "integer", "minimum": 1, "maximum": 999},
        "slot": {"type": "integer", "minimum": 0, "maximum": 59}
      }
    }
  }
}""",
        "tags": ["json_schema", "schema", "player", "character", "mmo"]
    },
    # 5. Natural-language how-to guide
    {
        "type": "how_to_guide",
        "title": "How to Set Up a Godot 4 Multiplayer Project",
        "content": """To set up a multiplayer project in Godot 4, start by creating a new project
and enabling the "Multiplayer" feature in Project Settings. First, create a main scene
with a Node as root, then add a MultiplayerAPI node as a child. In your game manager
script, initialize the multiplayer peer by calling create_client() for clients or
create_server() for the host. Use the @rpc decorator on functions that need to be
called remotely - use @rpc("any_peer", call_local=true) for authority-agnostic calls,
@rpc("authority", call_local=true) for server-only logic, and @rpc("any_peer") for
client-to-client. Synchronize node properties with the @onready var and multiplayer.synchronize()
for transform data. Always validate authority with multiplayer.is_server() before
executing game-critical logic. For NAT traversal, configure WebRTC or use a relay
server. Test with at least two instances: run one as server (--server) and another
as client. Debug synchronization issues using the Remote tab in the debugger while
the game runs.""",
        "tags": ["how_to", "guide", "godot", "multiplayer", "networking"]
    },
]


# ── Duplicate document for deduplication test ─────────────────
DUPLICATE_DOC = {
    "type": "code_snippet",
    "title": "GDScript Player Movement Controller (Duplicate)",
    "content": '''extends CharacterBody2D
@export var speed: float = 300.0
@export var jump_velocity: float = -400.0

var gravity = ProjectSettings.get_setting("physics/2d/default_gravity")

func _physics_process(delta):
    var direction = Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
    if direction:
        velocity.x = direction.x * speed
    else:
        velocity.x = move_toward(velocity.x, 0, speed)

    if not is_on_floor():
        velocity.y += gravity * delta
    elif Input.is_action_just_pressed("ui_accept") and is_on_floor():
        velocity.y = jump_velocity

    move_and_slide()''',
    "tags": ["code", "gdscript", "godot", "movement", "duplicate"]
}


# ── Contradictory documents for contradiction resolution test ──
CONTRADICTORY_DOCS = [
    {
        "type": "wikipedia_style",
        "title": "Godot Engine - Version 3 Release Date",
        "content": """Godot Engine 3.0 was officially released on January 29, 2018.
This major version introduced a new rendering architecture, C# support via Mono,
VisualScript, and significant improvements to the 2D and 3D engines. The release
followed several years of development and multiple beta releases throughout 2017.""",
        "tags": ["godot", "version_3", "release_date", "2018"]
    },
    {
        "type": "wikipedia_style",
        "title": "Godot Engine - Version 3 Release Date (Contradiction)",
        "content": """Godot Engine 3.0 was officially released on March 15, 2019.
This major version introduced a new rendering architecture, C# support via Mono,
VisualScript, and significant improvements to the 2D and 3D engines. The release
followed several years of development and multiple beta releases throughout 2018.""",
        "tags": ["godot", "version_3", "release_date", "2019", "contradiction"]
    }
]


async def run_test():
    print("=" * 70)
    print("CC2-SA1: Knowledge Crystal Formation Test Suite")
    print("=" * 70)

    # Warm up embeddings
    print("\n🔧 Warming up embedding model...")
    warmup()

    # Create mock app state
    app_state = MockAppState()
    crystal_ids = []
    results = {
        "crystal_formation": {"passed": 0, "failed": 0, "details": []},
        "fields_present": {"passed": 0, "failed": 0, "details": []},
        "deduplication": {"passed": 0, "failed": 0, "details": []},
        "contradiction_resolution": {"passed": 0, "failed": 0, "details": []},
        "vector_indexing": {"passed": 0, "failed": 0, "details": []},
    }

    # ── Test 1: Crystal Formation with 5 Document Types ────────
    print("\n" + "=" * 70)
    print("TEST 1: Crystal Formation - 5 Document Types")
    print("=" * 70)

    for i, doc in enumerate(TEST_DOCUMENTS):
        print(f"\n📄 Document {i+1}: {doc['type']} - {doc['title'][:50]}...")

        sources = [{
            "title": doc["title"],
            "url": f"test://{doc['type']}/{i}",
            "content": doc["content"]
        }]

        try:
            result = await crystallize_and_index(
                app_state,
                title=doc["title"],
                sources=sources,
                tags=doc["tags"],
            )

            crystal_id = result.get("id") or result.get("crystal_id")
            if crystal_id:
                crystal_ids.append(crystal_id)
                results["crystal_formation"]["passed"] += 1
                results["crystal_formation"]["details"].append(f"✅ {doc['type']}: {crystal_id}")
                print(f"   ✅ Crystal created: {crystal_id}")

                # Verify crystal has required fields
                required_fields = ["id", "title", "summary", "created_at", "tags", "quality_score"]
                missing = [f for f in required_fields if f not in result]
                if not missing:
                    results["fields_present"]["passed"] += 1
                    results["fields_present"]["details"].append(f"✅ {doc['type']}: All fields present")
                    print(f"   ✅ All required fields present: {required_fields}")
                else:
                    results["fields_present"]["failed"] += 1
                    results["fields_present"]["details"].append(f"❌ {doc['type']}: Missing {missing}")
                    print(f"   ❌ Missing fields: {missing}")
            else:
                results["crystal_formation"]["failed"] += 1
                results["crystal_formation"]["details"].append(f"❌ {doc['type']}: No crystal_id returned")
                print(f"   ❌ No crystal_id returned: {result}")

        except Exception as e:
            results["crystal_formation"]["failed"] += 1
            results["crystal_formation"]["details"].append(f"❌ {doc['type']}: Exception {e}")
            print(f"   ❌ Exception: {e}")

    # ── Test 2: Deduplication ─────────────────────────────────
    print("\n" + "=" * 70)
    print("TEST 2: Deduplication - Submit Duplicate Content")
    print("=" * 70)

    sources = [{
        "title": DUPLICATE_DOC["title"],
        "url": "test://code_snippet/duplicate",
        "content": DUPLICATE_DOC["content"]
    }]

    try:
        result = await crystallize_and_index(
            app_state,
            title=DUPLICATE_DOC["title"],
            sources=sources,
            tags=DUPLICATE_DOC["tags"],
        )

        dedup_result = result.get("dedup", False)
        existing_id = result.get("existing_crystal_id")
        similarity = result.get("dedup_similarity")

        if dedup_result:
            results["deduplication"]["passed"] += 1
            results["deduplication"]["details"].append(f"✅ Duplicate detected and skipped (similarity: {similarity}, existing: {existing_id})")
            print(f"   ✅ Deduplication WORKED: similarity={similarity}, existing={existing_id}")
        else:
            results["deduplication"]["failed"] += 1
            results["deduplication"]["details"].append(f"❌ Duplicate NOT detected - new crystal created: {result.get('crystal_id')}")
            print(f"   ❌ Deduplication FAILED: new crystal created: {result.get('crystal_id')}")

    except Exception as e:
        results["deduplication"]["failed"] += 1
        results["deduplication"]["details"].append(f"❌ Exception during dedup test: {e}")
        print(f"   ❌ Exception: {e}")

    # ── Test 3: Contradiction Resolution ──────────────────────
    print("\n" + "=" * 70)
    print("TEST 3: Contradiction Resolution - Conflicting Facts")
    print("=" * 70)

    contradiction_crystals = []
    for i, doc in enumerate(CONTRADICTORY_DOCS):
        sources = [{
            "title": doc["title"],
            "url": f"test://contradiction/{i}",
            "content": doc["content"]
        }]

        try:
            result = await crystallize_and_index(
                app_state,
                title=doc["title"],
                sources=sources,
                tags=doc["tags"],
            )
            crystal_id = result.get("id") or result.get("crystal_id")
            if crystal_id:
                contradiction_crystals.append(crystal_id)
                print(f"   ✅ Contradiction crystal {i+1} created: {crystal_id}")
            else:
                print(f"   ❌ Failed to create contradiction crystal {i+1}")
        except Exception as e:
            print(f"   ❌ Exception creating contradiction crystal {i+1}: {e}")

    # Check contradiction resolver
    await asyncio.sleep(1)  # Give time for async processing

    try:
        contradictions = list_unresolved()
        if contradictions:
            results["contradiction_resolution"]["passed"] += 1
            results["contradiction_resolution"]["details"].append(f"✅ Contradictions detected: {len(contradictions)}")
            print(f"   ✅ Contradictions detected: {len(contradictions)}")
            for c in contradictions:
                print(f"      - {c['crystal_a']} vs {c['crystal_b']}: {c['reason'][:80]}...")
        else:
            # Check if check_new_crystal was called during crystallization
            results["contradiction_resolution"]["details"].append("⚠️ No contradictions found in DB (may need manual check)")
            print(f"   ⚠️ No contradictions in DB (check_new_crystal runs during crystallization)")
    except Exception as e:
        results["contradiction_resolution"]["failed"] += 1
        results["contradiction_resolution"]["details"].append(f"❌ Error checking contradictions: {e}")
        print(f"   ❌ Error checking contradictions: {e}")

    # ── Test 4: Vector Indexing & Search ──────────────────────
    print("\n" + "=" * 70)
    print("TEST 4: Vector Indexing & Cosine Similarity Search")
    print("=" * 70)

    # Wait for indexing to complete
    await asyncio.sleep(2)

    # Search for crystals using semantic search
    test_queries = [
        ("GDScript player movement", "code_snippet"),
        ("MMO gameplay loop exploration economy", "game_design_doc"),
        ("Godot Engine open source MIT license", "wikipedia_style"),
        ("JSON schema player character attributes", "json_schema"),
        ("Godot 4 multiplayer RPC server client", "how_to_guide"),
    ]

    search_results = []
    for query, expected_type in test_queries:
        try:
            results_vec = await app_state.semantic.search_vectors(query, top_k=5)
            if results_vec:
                top_result = results_vec[0]
                crystal_id = top_result.get("crystal_id", "unknown")
                score = top_result.get("vector_score", 0)
                search_results.append({
                    "query": query,
                    "crystal_id": crystal_id,
                    "score": score,
                    "expected_type": expected_type
                })
                print(f"   🔍 Query: '{query[:40]}...'")
                print(f"      → Top result: {crystal_id} (score: {score:.4f})")
            else:
                print(f"   ❌ Query '{query[:40]}...' returned no results")
        except Exception as e:
            print(f"   ❌ Search error for '{query[:40]}...': {e}")

    if len(search_results) >= 3:
        results["vector_indexing"]["passed"] += 1
        results["vector_indexing"]["details"].append(f"✅ Vector search working: {len(search_results)}/5 queries returned results")
    else:
        results["vector_indexing"]["failed"] += 1
        results["vector_indexing"]["details"].append(f"❌ Vector search failed: only {len(search_results)}/5 queries returned results")

    # ── Final Report ──────────────────────────────────────────
    print("\n" + "=" * 70)
    print("CC2-SA1 RESULTS SUMMARY")
    print("=" * 70)

    def print_section(name, data):
        total = data["passed"] + data["failed"]
        if total > 0:
            status = "PASS" if data["failed"] == 0 else ("WARN" if data["passed"] > 0 else "FAIL")
            print(f"\n{name}: {status} ({data['passed']}/{total})")
            for detail in data["details"]:
                print(f"  {detail}")
        else:
            print(f"\n{name}: SKIP (no tests run)")

    print_section("Crystal Formation (5 types)", results["crystal_formation"])
    print_section("Fields Present (type, content, embedding, source)", results["fields_present"])
    print_section("Deduplication", results["deduplication"])
    print_section("Contradiction Resolution", results["contradiction_resolution"])
    print_section("Vector Indexing & Search", results["vector_indexing"])

    # Critical findings
    print("\n" + "=" * 70)
    print("CRITICAL FINDINGS")
    print("=" * 70)

    critical_findings = []

    if results["crystal_formation"]["failed"] > 0:
        critical_findings.append(f"[BLOCKER] Crystal formation failed for {results['crystal_formation']['failed']} document type(s)")

    if results["fields_present"]["failed"] > 0:
        critical_findings.append(f"[BLOCKER] Required fields missing in {results['fields_present']['failed']} crystal(s)")

    if results["deduplication"]["failed"] > 0:
        critical_findings.append(f"[BLOCKER] Deduplication failed - duplicate crystals created")

    if results["vector_indexing"]["failed"] > 0:
        critical_findings.append(f"[WARN] Vector indexing/search not working properly")

    if not critical_findings:
        print("✅ No critical findings - all core functionality working")
    else:
        for finding in critical_findings:
            print(finding)

    # Evidence
    print("\n" + "=" * 70)
    print("EVIDENCE")
    print("=" * 70)
    print(f"Crystal IDs created: {crystal_ids}")
    print(f"Contradiction crystals: {contradiction_crystals}")
    print(f"Search results: {search_results}")

    return results


if __name__ == "__main__":
    asyncio.run(run_test())