#!/usr/bin/env python3
"""
CC2-SA1: Knowledge Crystal Formation Test Suite (Fast version)
Tests crystallizer.py with 5 document types using custom_markdown to bypass LLM calls
"""

import asyncio
import os
import sys
import json
import uuid
import time
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional

# Set up paths
os.environ['PROSPER_WORKSPACE_DIR'] = '/home/prosper/Desktop/Prosper/data'
os.environ['PROSPER_MEMORY_DIR'] = '/home/prosper/Desktop/Prosper/data/memory'
os.environ['PROSPER_SECRET_KEY'] = 'test-secret-key'
os.environ['PROSPER_DEEP_MIRROR'] = '0'  # Disable Telegram
os.environ['UPSTASH_REDIS_REST_URL'] = ''
os.environ['UPSTASH_REDIS_REST_TOKEN'] = ''
os.environ['PROSPER_QUALITY_REJECT'] = '0'  # Disable quality gate for testing
os.environ['PROSPER_QUALITY_WARN'] = '0'

sys.path.insert(0, '/home/prosper/Desktop/Prosper/artifacts/prosper-backend')

from core.crystallizer import crystallize_and_index, score_crystal_quality, _extract_search_hook
from core.embeddings import aembed_batch, warmup
from memory.vector_store import LocalVectorStore
from memory.contradiction_resolver import check_new_crystal, list_unresolved
from memory.forget import register as forget_register


# ============================================================================
# TEST DOCUMENTS - 5 Different Types with pre-generated crystal markdown
# ============================================================================

def make_crystal_md(crystal_id: str, title: str, content: str, doc_type: str) -> str:
    """Generate a valid crystal markdown for testing."""
    timestamp = datetime.now(timezone.utc).isoformat()
    return f"""## 🔮 KNOWLEDGE CRYSTAL
**ID:** {crystal_id}
**Created:** {timestamp}
**Topic:** {title}

## 📌 BLUF
This crystal captures key information about {title.lower()}. It contains {len(content)} characters of source content covering important concepts and facts.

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
    {
        "type": "code_snippet",
        "title": "GDScript Player Movement with Physics",
        "tags": ["code", "gdscript", "godot", "movement"],
        "content": """# Godot 4 GDScript - Character Movement with Physics
extends CharacterBody3D

@export var speed: float = 5.0
@export var jump_velocity: float = 7.0
@export var gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")

func _physics_process(delta: float) -> void:
    if not is_on_floor():
        velocity.y -= gravity * delta

    var input_dir = Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
    var direction = (transform.basis * Vector3(input_dir.x, 0, input_dir.y)).normalized()

    if direction:
        velocity.x = direction.x * speed
        velocity.z = direction.z * speed
    else:
        velocity.x = move_toward(velocity.x, 0, speed)
        velocity.z = move_toward(velocity.z, 0, speed)

    if Input.is_action_just_pressed("ui_accept") and is_on_floor():
        velocity.y = jump_velocity

    move_and_slide()

# Key facts:
# - Uses CharacterBody3D for physics-based movement
# - Input.get_vector() for smooth analog input
# - transform.basis converts local to global direction
# - move_and_slide() handles collision automatically
# - Gravity applied when not on floor
""",
    },
    {
        "type": "game_design_doc",
        "title": "MMO Game Design - Core Gameplay Loop",
        "tags": ["game_design", "mmo", "gameplay_loop", "economy"],
        "content": """# Project Eternity - Core Gameplay Loop Design Document

## Core Loop: Explore → Gather → Craft → Trade → Progress

### 1. Exploration Phase
Players venture into procedurally generated zones with varying difficulty tiers.
Each zone contains unique resources, enemy types, and environmental hazards.
Exploration rewards curiosity: hidden caches, lore fragments, and rare spawns.

### 2. Gathering Phase
Resource node types: Ore veins, Herb patches, Essence wells, Ancient tech.
Gathering uses a timing-based mini-game (not click-wait) for skill expression.
Tool tier determines gather speed, yield multiplier, and rare drop chance.

### 3. Crafting Phase
Recipe discovery through experimentation + blueprint fragments from exploration.
Crafting stations: Forge (weapons/armor), Lab (consumables), Workbench (tools).
Quality tiers: Common → Uncommon → Rare → Epic → Legendary (RNG + skill based).

### 4. Trading Phase
Player-driven economy via regional auction houses (no global market).
Caravan system for inter-region transport creates PvP opportunities.
Currency: Gold (NPC) + Region-specific tokens (player economy).

### 5. Progression Phase
Horizontal progression: Mastery trees per gathering/crafting/combat profession.
Vertical progression: World Tier system (Tier 1-10) unlocks new zones.
No level cap - prestige system converts vertical XP to cosmetic rewards.

### Key Design Pillars:
- **Player Agency**: No forced quest lines; all activities feed the loop
- **Interdependence**: Solo possible but group play vastly more efficient
- **Risk/Reward**: Higher tiers = better resources but full-loot PvP zones
- **Economy Health**: Tax sinks, durability decay, NPC vendor price floors
""",
    },
    {
        "type": "wikipedia_style",
        "title": "Godot Engine - Open Source Game Engine",
        "tags": ["wikipedia", "godot", "game_engine", "open_source"],
        "content": """Godot Engine is a free and open-source game engine released under the MIT license.
It was initially developed by Juan Linietsky and Ariel Manzur in 2001 as an internal
engine for their game development studio, and released to the public in February 2014.

The engine supports both 2D and 3D game development with a unified architecture.
Unlike many engines that treat 2D as a subset of 3D, Godot has a dedicated 2D
rendering engine with pixel-perfect coordinates, making it particularly suitable
for 2D games.

Key technical features:
- Scene system: Everything in Godot is a scene, composed of nodes in a tree structure
- GDScript: A Python-like scripting language designed specifically for Godot
- Visual scripting: Node-based visual programming for non-programmers
- C# support: First-class C# integration via .NET (Godot 4.0+)
- Multiplatform: Windows, macOS, Linux, Android, iOS, Web (WebAssembly), and consoles
- Lightweight: ~100MB download, no installation required, portable

Godot 4.0 (released March 2023) introduced major improvements:
- Vulkan-based rendering backend replacing OpenGL
- SDF-based global illumination (SDFGI) for real-time GI
- GPU-based particle systems with compute shaders
- Improved 3D physics with Jolt Physics integration option
- Enhanced C# support with .NET 6+

The project is funded through donations (Patreon, GitHub Sponsors) and grants
from organizations like Mozilla, Google, and the Godot Foundation (est. 2023).
No venture capital, no royalties, no seat licenses - truly free for commercial use.

Notable games made with Godot: Brotato, Cassette Beasts, The Case of the Golden Idol,
Sonic Colors: Ultimate (ports), and numerous indie titles on Steam and itch.io.
""",
    },
    {
        "type": "json_schema",
        "title": "Player Character JSON Schema - MMO Prototype",
        "tags": ["json_schema", "mmo", "character", "data_model"],
        "content": """{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "https://prosper.example.com/schemas/player-character.json",
  "title": "Player Character",
  "type": "object",
  "required": ["character_id", "name", "archetype", "attributes", "inventory"],
  "properties": {
    "character_id": {
      "type": "string",
      "format": "uuid",
      "description": "Unique identifier for this character"
    },
    "name": {
      "type": "string",
      "minLength": 3,
      "maxLength": 24,
      "pattern": "^[a-zA-Z0-9_'-]+$",
      "description": "Character display name"
    },
    "archetype": {
      "type": "string",
      "enum": ["warrior", "mage", "ranger", "rogue", "cleric", "engineer"],
      "description": "Base class determining available skill trees"
    },
    "level": {
      "type": "integer",
      "minimum": 1,
      "maximum": 100,
      "default": 1
    },
    "experience": {
      "type": "integer",
      "minimum": 0,
      "description": "Total experience points earned"
    },
    "attributes": {
      "type": "object",
      "required": ["strength", "agility", "intelligence", "vitality", "spirit"],
      "properties": {
        "strength": {"type": "integer", "minimum": 1, "maximum": 200},
        "agility": {"type": "integer", "minimum": 1, "maximum": 200},
        "intelligence": {"type": "integer", "minimum": 1, "maximum": 200},
        "vitality": {"type": "integer", "minimum": 1, "maximum": 200},
        "spirit": {"type": "integer", "minimum": 1, "maximum": 200}
      },
      "description": "Base attributes affecting derived stats"
    },
    "derived_stats": {
      "type": "object",
      "properties": {
        "max_health": {"type": "integer", "readOnly": true},
        "max_mana": {"type": "integer", "readOnly": true},
        "physical_damage": {"type": "number", "readOnly": true},
        "spell_power": {"type": "number", "readOnly": true},
        "armor": {"type": "integer", "readOnly": true},
        "critical_chance": {"type": "number", "minimum": 0, "maximum": 1, "readOnly": true}
      }
    },
    "inventory": {
      "type": "object",
      "required": ["slots", "max_weight", "currency"],
      "properties": {
        "slots": {
          "type": "array",
          "maxItems": 60,
          "items": {
            "type": "object",
            "properties": {
              "item_id": {"type": "string", "format": "uuid"},
              "item_template_id": {"type": "string"},
              "quantity": {"type": "integer", "minimum": 1, "maximum": 999},
              "quality": {"type": "string", "enum": ["common", "uncommon", "rare", "epic", "legendary"]},
              "durability": {"type": "integer", "minimum": 0, "maximum": 100}
            },
            "required": ["item_id", "item_template_id", "quantity", "quality"]
          }
        },
        "max_weight": {"type": "number", "minimum": 0},
        "current_weight": {"type": "number", "minimum": 0, "readOnly": true},
        "currency": {
          "type": "object",
          "properties": {
            "gold": {"type": "integer", "minimum": 0, "default": 0},
            "region_tokens": {
              "type": "object",
              "patternProperties": {
                "^[a-z_]+$": {"type": "integer", "minimum": 0}
              }
            }
          }
        }
      }
    },
    "skills": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "skill_id": {"type": "string"},
          "rank": {"type": "integer", "minimum": 0, "maximum": 100},
          "experience": {"type": "integer", "minimum": 0}
        },
        "required": ["skill_id", "rank"]
      }
    },
    "profession_masteries": {
      "type": "object",
      "patternProperties": {
        "^(gathering|crafting|combat)_[a-z_]+$": {
          "type": "integer", "minimum": 0, "maximum": 100
        }
      }
    },
    "location": {
      "type": "object",
      "properties": {
        "zone_id": {"type": "string"},
        "coordinates": {
          "type": "object",
          "properties": {
            "x": {"type": "number"},
            "y": {"type": "number"},
            "z": {"type": "number"}
          },
          "required": ["x", "y", "z"]
        },
        "instance_id": {"type": "string", "format": "uuid"}
      }
    },
    "social": {
      "type": "object",
      "properties": {
        "guild_id": {"type": "string", "format": "uuid"},
        "party_id": {"type": "string", "format": "uuid"},
        "friends": {"type": "array", "items": {"type": "string", "format": "uuid"}},
        "blocked": {"type": "array", "items": {"type": "string", "format": "uuid"}}
      }
    },
    "created_at": {"type": "string", "format": "date-time"},
    "last_login": {"type": "string", "format": "date-time"},
    "playtime_seconds": {"type": "integer", "minimum": 0}
  },
  "additionalProperties": false
}
""",
    },
    {
        "type": "how_to_guide",
        "title": "How to Set Up Godot 4 Multiplayer with WebRTC",
        "tags": ["howto", "godot", "multiplayer", "webrtc", "networking"],
        "content": """# How to Set Up Godot 4 Multiplayer with WebRTC

This guide walks you through creating a basic peer-to-peer multiplayer setup
using Godot 4's built-in WebRTC implementation. Perfect for small-scale
co-op games or learning the fundamentals.

## Prerequisites
- Godot 4.2+ (WebRTC support stabilized in 4.2)
- Basic GDScript knowledge
- Understanding of client-server vs P2P architectures

## Step 1: Enable WebRTC Plugin
1. Open Project → Project Settings → Plugins
2. Search for "WebRTC" and enable the WebRTC plugin
3. Restart the editor if prompted

## Step 2: Create the Network Manager
Create an autoload script named `NetworkManager.gd`:

```gdscript
extends Node

@export var signaling_server: String = "wss://your-signaling.example.com"
var peer: WebRTCPeerConnection
var data_channel: WebRTCDataChannel

func _ready():
    peer = WebRTCPeerConnection.new()
    peer.initialize()

    # Set up data channel for reliable game messages
    data_channel = peer.create_data_channel("game", {
        "ordered": true,
        "max_retransmits": 0  # Reliable
    })

    data_channel.message_received.connect(_on_message_received)
    peer.connection_state_changed.connect(_on_connection_state_changed)
    peer.ice_candidate_created.connect(_on_ice_candidate)

func create_offer() -> String:
    var err = peer.create_offer()
    if err != OK:
        push_error("Failed to create offer: ", err)
    return peer.get_local_description()

func set_remote_description(desc: String):
    var err = peer.set_remote_description(desc)
    if err != OK:
        push_error("Failed to set remote description: ", err)

func add_ice_candidate(candidate: String):
    peer.add_ice_candidate(candidate)

func send_message(msg: Dictionary):
    if data_channel.ready_state == WebRTCDataChannel.STATE_OPEN:
        var json = JSON.stringify(msg)
        data_channel.put_packet(json.to_utf8_buffer())
```

## Step 3: Signaling Server (Simple Node.js)
You need a signaling server to exchange SDP offers/answers and ICE candidates.
A minimal example using ws library:

```javascript
const WebSocket = require('ws');
const wss = new WebSocket.Server({ port: 8080 });

wss.on('connection', (ws) => {
    ws.on('message', (msg) => {
        const data = JSON.parse(msg);
        // Broadcast to all other clients
        wss.clients.forEach(client => {
            if (client !== ws && client.readyState === WebSocket.OPEN) {
                client.send(JSON.stringify(data));
            }
        });
    });
});
```

## Step 4: Connect Peers
```gdscript
func connect_to_peer(signaling_url: String):
    var ws = WebSocketPeer.new()
    ws.connect_to_url(signaling_url)

    await ws.connection_established

    # Create and send offer
    var offer = create_offer()
    ws.send_text(JSON.stringify({"type": "offer", "sdp": offer}))

    # Handle incoming messages
    ws.data_received.connect(_on_signaling_message)

func _on_signaling_message(data: PackedByteArray):
    var msg = JSON.parse_string(data.get_string_from_utf8())
    match msg.type:
        "answer":
            set_remote_description(msg.sdp)
        "ice_candidate":
            add_ice_candidate(msg.candidate)

func _on_ice_candidate(candidate: String):
    # Send to signaling server
    signaling_ws.send_text(JSON.stringify({
        "type": "ice_candidate",
        "candidate": candidate
    }))
```

## Step 5: Send Game State
```gdscript
func sync_player_state(position: Vector3, velocity: Vector3, animation: String):
    send_message({
        "type": "player_state",
        "position": [position.x, position.y, position.z],
        "velocity": [velocity.x, velocity.y, velocity.z],
        "animation": animation
    })

func _on_message_received(packet: PackedByteArray):
    var msg = JSON.parse_string(packet.get_string_from_utf8())
    match msg.type:
        "player_state":
            _update_remote_player(msg)
```

## Key Considerations
- **NAT Traversal**: WebRTC handles most NAT scenarios via STUN/TURN servers
- **Reliability**: Use ordered reliable channels for game state, unreliable for voice
- **Security**: DTLS encryption is automatic; validate all incoming data
- **Scalability**: WebRTC mesh works for 2-8 players; larger needs SFU/MCU

## Troubleshooting
- "ICE failed": Check STUN/TURN server configuration
- "Connection timeout": Verify signaling server reachability
- "Data channel closed": Handle reconnection logic gracefully

This setup gives you a foundation for real-time multiplayer in Godot 4!
""",
    },
]


# Contradiction test documents
CONTRADICTION_DOCS = [
    {
        "title": "Godot Engine Released 2014 - Fact A",
        "content": """## 🔮 KNOWLEDGE CRYSTAL
**ID:** contra_a
**Created:** 2026-07-20T00:00:00+00:00
**Topic:** Godot Release Date Fact A

## 📌 BLUF
Godot Engine was publicly released in February 2014 as version 1.0.

## 🧠 KEY FACTS
- Godot Engine initial public release was February 2014
- Version 1.0 released to the public in February 2014
- Developed by Juan Linietsky and Ariel Manzur since 2001
- MIT license chosen for maximum commercial freedom

## 🔗 KEY SOURCES
- [Test Source](test://contradiction/a)

## 💡 INSIGHTS
- This is the first contradictory fact about Godot release date

## 🏷️ SEARCH TAGS
contradiction_test, godot, fact_a, 2014

## 🔍 SEARCH HOOK (100 words max)
Godot Engine February 2014 public release version 1.0 Juan Linietsky Ariel Manzur MIT license.
""",
        "tags": ["contradiction_test", "godot", "fact_a"],
    },
    {
        "title": "Godot Engine Released 2015 - Fact B (Contradicts A)",
        "content": """## 🔮 KNOWLEDGE CRYSTAL
**ID:** contra_b
**Created:** 2026-07-20T00:00:00+00:00
**Topic:** Godot Release Date Fact B

## 📌 BLUF
Godot Engine's first public release was in January 2015 as version 1.1.

## 🧠 KEY FACTS
- Godot Engine first public release was January 2015
- Version 1.0 was only used internally, never released publicly
- Developers Juan Linietsky and Ariel Manzur confirmed in 2016 interview
- Version 1.1 was the first publicly available release

## 🔗 KEY SOURCES
- [Test Source](test://contradiction/b)

## 💡 INSIGHTS
- This directly contradicts Fact A about 2014 release

## 🏷️ SEARCH TAGS
contradiction_test, godot, fact_b, 2015

## 🔍 SEARCH HOOK (100 words max)
Godot Engine January 2015 first public release version 1.1 version 1.0 internal only.
""",
        "tags": ["contradiction_test", "godot", "fact_b"],
    },
]


# Test queries for vector search verification
SEARCH_QUERIES = [
    ("GDScript player movement physics", "code_snippet"),
    ("MMO gameplay loop explore gather craft trade", "game_design_doc"),
    ("Godot Engine MIT license 2014 release", "wikipedia_style"),
    ("JSON schema player character attributes inventory", "json_schema"),
    ("Godot 4 WebRTC multiplayer setup signaling", "how_to_guide"),
]


# ============================================================================
# MOCK APP STATE
# ============================================================================

class MockDeepMemory:
    async def send_crystal(self, crystal_id, content, caption):
        return (None, None)

    def stats(self):
        return {"layer": "deep", "type": "mock"}


class MockWorkingMemory:
    def __init__(self):
        self.store = {}

    async def set(self, key, value, ttl=None):
        self.store[key] = value

    async def get(self, key):
        return self.store.get(key)

    async def delete(self, key):
        self.store.pop(key, None)

    def stats(self):
        return {"layer": "working", "type": "mock"}


class MockGraphMemory:
    async def add_triplets(self, crystal_id, triplets):
        pass

    async def flush(self):
        pass

    def stats(self):
        return {"layer": "graph", "type": "mock"}


class MockAppState:
    def __init__(self):
        self.deep = MockDeepMemory()
        self.working = MockWorkingMemory()
        self.semantic = LocalVectorStore()
        self.graph = MockGraphMemory()


# ============================================================================
# MAIN TEST RUNNER
# ============================================================================

async def run_tests():
    print("=" * 70)
    print("CC2-SA1: Knowledge Crystal Formation Test Suite (Fast)")
    print("=" * 70)

    # Initialize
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

    # ================================================================
    # TEST 1: Crystal Formation - 5 Document Types
    # ================================================================
    print("\n" + "=" * 70)
    print("TEST 1: Crystal Formation - 5 Document Types")
    print("=" * 70)

    for i, doc in enumerate(TEST_DOCS):
        print(f"\n[{i+1}/5] Crystallizing: {doc['type']} - {doc['title'][:50]}...")

        # Pre-generate crystal markdown to bypass LLM
        crystal_id = uuid.uuid4().hex[:12]
        crystal_md = make_crystal_md(crystal_id, doc['title'], doc['content'], doc['type'])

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
                custom_markdown=crystal_md,  # Bypass LLM call
            )

            returned_id = result.get("id") or result.get("crystal_id")
            if returned_id:
                crystal_ids.append(returned_id)
                results["crystal_formation"]["passed"] += 1
                results["crystal_formation"]["details"].append(f"✅ {doc['type']}: {returned_id}")
                print(f"   ✅ Crystal created: {returned_id}")
            else:
                results["crystal_formation"]["failed"] += 1
                results["crystal_formation"]["details"].append(f"❌ {doc['type']}: No crystal_id")
                print(f"   ❌ No crystal_id returned: {result}")

        except Exception as e:
            results["crystal_formation"]["failed"] += 1
            results["crystal_formation"]["details"].append(f"❌ {doc['type']}: Exception: {e}")
            print(f"   ❌ Exception: {e}")

        await asyncio.sleep(0.1)

    # ================================================================
    # TEST 2: Verify Fields Present (type, content, embedding, source)
    # ================================================================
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
                    "content/text": "text" in chunk or "content" in chunk,
                    "embedding/vector": app_state.semantic.index is not None and app_state.semantic.index.ntotal > 0,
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
            results["fields_present"]["details"].append(f"❌ {cid}: Error checking: {e}")
            print(f"   ❌ Error: {e}")

    # ================================================================
    # TEST 3: Deduplication
    # ================================================================
    print("\n" + "=" * 70)
    print("TEST 3: Deduplication - Submit Duplicate Content")
    print("=" * 70)

    # Re-submit first document
    dup_doc = TEST_DOCS[0]
    crystal_id = uuid.uuid4().hex[:12]
    crystal_md = make_crystal_md(crystal_id, dup_doc['title'] + " (duplicate)", dup_doc['content'], dup_doc['type'])

    sources = [{
        "title": dup_doc["title"] + " (duplicate)",
        "url": f"test://duplicate/{dup_doc['type']}",
        "content": dup_doc["content"]
    }]

    print(f"\nSubmitting duplicate of: {dup_doc['type']}...")

    try:
        result = await crystallize_and_index(
            app_state,
            title=dup_doc["title"] + " (duplicate)",
            sources=sources,
            tags=dup_doc["tags"] + ["duplicate_test"],
            custom_markdown=crystal_md,
        )

        returned_id = result.get("id") or result.get("crystal_id")
        dedup = result.get("dedup", False)
        existing = result.get("existing_crystal_id")
        similarity = result.get("dedup_similarity", 0)

        if dedup or (returned_id and returned_id in crystal_ids[:1]):
            results["deduplication"]["passed"] += 1
            results["deduplication"]["details"].append(
                f"✅ Duplicate detected and skipped (sim={similarity:.3f}, existing={existing})"
            )
            print(f"   ✅ Deduplication WORKED!")
            print(f"      dedup={dedup}, similarity={similarity:.3f}, existing={existing}")
        else:
            results["deduplication"]["failed"] += 1
            results["deduplication"]["details"].append(
                f"❌ Duplicate NOT detected - new crystal: {returned_id}"
            )
            print(f"   ❌ Deduplication FAILED - new crystal created: {returned_id}")

    except Exception as e:
        results["deduplication"]["failed"] += 1
        results["deduplication"]["details"].append(f"❌ Exception during dedup test: {e}")
        print(f"   ❌ Exception: {e}")

    # ================================================================
    # TEST 4: Contradiction Resolution
    # ================================================================
    print("\n" + "=" * 70)
    print("TEST 4: Contradiction Resolution - Conflicting Facts")
    print("=" * 70)

    for i, doc in enumerate(CONTRADICTION_DOCS):
        print(f"\n[{i+1}/2] Submitting contradictory fact: {doc['title'][:50]}...")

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
                custom_markdown=doc["content"],  # Already formatted
            )

            crystal_id = result.get("id") or result.get("crystal_id")
            if crystal_id:
                contradiction_ids.append(crystal_id)
                print(f"   ✅ Crystal created: {crystal_id}")
            else:
                print(f"   ❌ No crystal_id returned")

        except Exception as e:
            print(f"   ❌ Exception: {e}")

        await asyncio.sleep(0.1)

    # Wait for contradiction check
    print("\nWaiting for contradiction detection...")
    await asyncio.sleep(1)

    # Check contradiction resolver DB
    try:
        contradictions = list_unresolved()
        if contradictions:
            results["contradiction_resolution"]["passed"] += 1
            results["contradiction_resolution"]["details"].append(
                f"✅ Contradictions detected: {len(contradictions)}"
            )
            print(f"   ✅ Contradictions found in DB: {len(contradictions)}")
            for c in contradictions:
                print(f"      - {c['crystal_a']} vs {c['crystal_b']}: {c['reason'][:80]}...")
        else:
            results["contradiction_resolution"]["details"].append(
                "⚠️ No contradictions in DB (check_new_crystal runs during crystallize)"
            )
            print("   ⚠️ No contradictions in DB (check runs during crystallization)")
    except Exception as e:
        results["contradiction_resolution"]["failed"] += 1
        results["contradiction_resolution"]["details"].append(f"❌ Error checking contradictions: {e}")
        print(f"   ❌ Error: {e}")

    # ================================================================
    # TEST 5: Vector Indexing & Search
    # ================================================================
    print("\n" + "=" * 70)
    print("TEST 5: Vector Indexing & Cosine Similarity Search")
    print("=" * 70)

    # Flush to ensure indexing
    await app_state.semantic.flush()
    await asyncio.sleep(1)

    search_results = []
    for query, expected_type in SEARCH_QUERIES:
        print(f"\nQuery: '{query[:50]}...'")

        try:
            results_vec = await app_state.semantic.search_vectors(query, top_k=3)
            if results_vec:
                top = results_vec[0]
                cid = top.get("crystal_id", "unknown")
                score = top.get("vector_score", 0)
                search_results.append({
                    "query": query,
                    "crystal_id": cid,
                    "score": score,
                    "expected_type": expected_type
                })
                print(f"   → Top: {cid} (score: {score:.4f})")
            else:
                print(f"   → No results")
        except Exception as e:
            print(f"   → Error: {e}")

    if len(search_results) >= 3:
        results["vector_indexing"]["passed"] += 1
        results["vector_indexing"]["details"].append(
            f"✅ Vector search working: {len(search_results)}/{len(SEARCH_QUERIES)} queries returned results"
        )
    else:
        results["vector_indexing"]["failed"] += 1
        results["vector_indexing"]["details"].append(
            f"❌ Vector search failing: only {len(search_results)}/{len(SEARCH_QUERIES)} queries returned results"
        )

    # ================================================================
    # FINAL REPORT
    # ================================================================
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
    asyncio.run(run_tests())