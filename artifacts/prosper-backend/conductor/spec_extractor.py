"""
spec_extractor.py — Phase 1 Core Component
===========================================
Extracts GameSpecIR from raw game specifications using LLM calls.
Algorithm:
1. Split raw spec into sections (by heading or ~500-token chunks)
2. For each chunk, run LLM extraction into GameSpecIR schema
3. Merge chunk outputs into one GameSpecIR object
4. Validate against game_spec_schema.json
5. Derive tier from domain count, numeric_table count, services[] length, keyword signals
6. Detect platforms from keywords, file extensions, explicit statements
7. If roblox in platforms: run RobloxIR extraction pass
8. If "open world" in genres: run OpenWorldIR extraction pass
9. If "rts" or "real-time strategy" in genres: run RTSIR extraction pass
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Optional

from jsonschema import validate, ValidationError

# Load schema
SCHEMA_PATH = Path(__file__).parent / "game_spec_schema.json"
with open(SCHEMA_PATH) as f:
    GAME_SPEC_SCHEMA = json.load(f)


@dataclass
class DomainEntry:
    name: str
    config: dict
    tier_min: int


@dataclass
class NumericTable:
    name: str
    rows: list[dict]


@dataclass
class EntityEntry:
    id: str
    name: str
    domain: str
    needs_sprite: bool
    needs_model_3d: bool
    needs_audio: bool
    properties: dict


@dataclass
class ServiceEntry:
    id: str
    name: str
    domains: list[str]


@dataclass
class RobloxIR:
    datastores: list[str]
    remote_events: list[str]
    remote_functions: list[str]
    game_passes: list[dict]
    dev_products: list[dict]
    services_used: list[str]


@dataclass
class OpenWorldIR:
    map_size_km: float
    chunk_size_m: float
    biomes: list[str]
    poi_types: list[str]
    procedural: bool
    fast_travel: bool


@dataclass
class RTSIR:
    factions: list[str]
    unit_types: list[str]
    pathfinding_algo: str
    fog_of_war: bool
    tech_tree_depth: int
    max_concurrent_units: int


@dataclass
class GameSpecIR:
    tier: int
    platforms: list[str]
    genres: list[str]
    domains: list[DomainEntry]
    numeric_tables: list[NumericTable]
    entities: list[EntityEntry]
    services: list[ServiceEntry]
    roblox: Optional[RobloxIR] = None
    open_world: Optional[OpenWorldIR] = None
    rts: Optional[RTSIR] = None

    def to_dict(self) -> dict:
        """Convert to dict for JSON serialization."""
        result = {
            "tier": self.tier,
            "platforms": self.platforms,
            "genres": self.genres,
            "domains": [asdict(d) for d in self.domains],
            "numeric_tables": [asdict(n) for n in self.numeric_tables],
            "entities": [asdict(e) for e in self.entities],
            "services": [asdict(s) for s in self.services],
        }
        if self.roblox:
            result["roblox"] = asdict(self.roblox)
        if self.open_world:
            result["open_world"] = asdict(self.open_world)
        if self.rts:
            result["rts"] = asdict(self.rts)
        return result


EXTRACTION_PROMPT = """You are Prosper's Spec Extractor. Extract structured data from a game specification into the GameSpecIR schema.

SCHEMA REFERENCE:
- GameSpecIR: tier (0-4), platforms[], genres[], domains[], numeric_tables[], entities[], services[]
- DomainEntry: name (matches domain_registry/ filename), config (validated against domain's schema), tier_min
- NumericTable: name, rows[] (verbatim row data - COPY NUMBERS EXACTLY, NEVER SUMMARIZE)
- EntityEntry: id (snake_case stable), name, domain, needs_sprite, needs_model_3d, needs_audio, properties (everything else)
- ServiceEntry: id, name, domains[] (which domains live in this service)
- RobloxIR: datastores[], remote_events[], remote_functions[], game_passes[], dev_products[], services_used[]
- OpenWorldIR: map_size_km, chunk_size_m, biomes[], poi_types[], procedural, fast_travel
- RTSIR: factions[], unit_types[], pathfinding_algo ("astar"|"flowfield"), fog_of_war, tech_tree_depth, max_concurrent_units

EXTRACTION RULES:
1. COPY ALL NUMERIC VALUES VERBATIM FROM THE SPEC. Do not round, approximate, or summarize.
2. Every named table in the spec becomes a NumericTable with exact column headers and row values.
3. Every named entity (ship class, enemy type, item, building, NPC, weapon, etc.) becomes an EntityEntry.
4. Detect domains by matching spec content to domain_registry/ filenames.
5. Tier derivation: count domains, numeric_tables, services; check keywords ("guild", "persistent world", "thousands of players", "MMO", "nation", "fleet")
6. Platform detection: explicit mentions, file extensions (.lua, .gd, .js, .py), keywords ("Roblox", "Godot", "Phaser", "Unity")
7. Genre detection: explicit genre statements, gameplay mechanics described

Return ONLY valid JSON matching GameSpecIR schema. No prose, no markdown.
"""

ROBLOX_EXTRACTION_PROMPT = """Extract Roblox-specific data from this game specification.

Return ONLY a JSON object with:
{
  "datastores": ["key1", "key2", ...],
  "remote_events": ["event1", "event2", ...],
  "remote_functions": ["func1", "func2", ...],
  "game_passes": [{"name": "...", "price_robux": 0, "perks": [...]}],
  "dev_products": [{"name": "...", "price_robux": 0, "description": "..."}],
  "services_used": ["ServerScriptService", "ReplicatedStorage", ...]
}

Look for: DataStore names, RemoteEvent/RemoteFunction names, Game Passes, Developer Products, Studio services mentioned.
If not specified, infer sensible defaults for the genre.
"""

OPEN_WORLD_EXTRACTION_PROMPT = """Extract Open World data from this game specification.

Return ONLY a JSON object with:
{
  "map_size_km": 0.0,
  "chunk_size_m": 0.0,
  "biomes": ["biome1", "biome2", ...],
  "poi_types": ["poi1", "poi2", ...],
  "procedural": true/false,
  "fast_travel": true/false
}

Look for: world/map size, chunk/streaming settings, biome lists, POI categories, procedural generation mentions, fast travel systems.
"""

RTS_EXTRACTION_PROMPT = """Extract RTS-specific data from this game specification.

Return ONLY a JSON object with:
{
  "factions": ["faction1", "faction2", ...],
  "unit_types": ["unit1", "unit2", ...],
  "pathfinding_algo": "astar" | "flowfield",
  "fog_of_war": true/false,
  "tech_tree_depth": 0,
  "max_concurrent_units": 0
}

Look for: faction names, unit types/classes, pathfinding mentions, fog of war, tech tree tiers, unit caps/supply.
"""


def split_into_chunks(text: str, max_tokens: int = 500) -> list[str]:
    """Split spec into sections by major headings (##, ###), or ~500-token chunks if unstructured."""
    # Try splitting by major markdown headings (## and ###) first
    # Don't split on # (top-level title) or comment lines
    heading_pattern = r'\n#{2,3} '
    parts = re.split(heading_pattern, text)

    if len(parts) > 1:
        # Has major headings - use them
        chunks = []
        for part in parts:
            part = part.strip()
            if part:
                chunks.append(part)
        return chunks

    # No clear major headings - split by ~500 tokens (roughly 2000 chars)
    chunks = []
    current = ""
    for line in text.split('\n'):
        current += line + '\n'
        if len(current) > 2000:
            chunks.append(current.strip())
            current = ""
    if current.strip():
        chunks.append(current.strip())

    return chunks


def load_domain_registry() -> dict[str, dict]:
    """Load all domain registry YAML files to get domain names and schemas."""
    import yaml

    registry_dir = Path(__file__).parent / "domain_registry"
    domains = {}

    if registry_dir.exists():
        for yaml_file in registry_dir.glob("*.yaml"):
            try:
                with open(yaml_file) as f:
                    data = yaml.safe_load(f)
                    if data and "name" in data:
                        domains[data["name"]] = data
            except Exception:
                pass

    return domains


async def extract_with_llm(prompt: str, system: str = "") -> dict:
    """Call LLM for extraction. Uses core.llm.llm_call."""
    try:
        from core.llm import llm_call
    except ImportError:
        # Fallback for testing
        return {}

    full_prompt = f"{system}\n\n{prompt}" if system else prompt
    response = await llm_call(full_prompt, max_tokens=4000)

    # Extract JSON from response
    text = response if isinstance(response, str) else str(response)

    # Try to find JSON object
    json_match = re.search(r'\{.*\}', text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group())
        except json.JSONDecodeError:
            pass

    # Try full text
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}


async def extract_game_spec_ir(raw_spec: str, title: str = "Untitled Game") -> GameSpecIR:
    """
    Main extraction function - converts raw spec text to GameSpecIR.
    """
    # Load domain registry for domain detection
    domain_registry = load_domain_registry()
    domain_names = list(domain_registry.keys())

    # Step 1: Split into chunks
    chunks = split_into_chunks(raw_spec)

    # Step 2: Extract from each chunk
    all_domains = []
    all_numeric_tables = []
    all_entities = []
    all_services = []
    detected_platforms = set()
    detected_genres = set()

    for chunk in chunks:
        extraction_prompt = f"""
SPEC CHUNK:
{chunk}

DOMAIN REGISTRY (match domain names exactly):
{json.dumps(domain_names, indent=2)}

Extract GameSpecIR data from this chunk. Return ONLY JSON matching the schema.
"""
        result = await extract_with_llm(extraction_prompt, EXTRACTION_PROMPT)

        if not result:
            continue

        # Merge results
        if "domains" in result:
            for d in result["domains"]:
                if d not in all_domains:
                    all_domains.append(d)

        if "numeric_tables" in result:
            all_numeric_tables.extend(result["numeric_tables"])

        if "entities" in result:
            all_entities.extend(result["entities"])

        if "services" in result:
            all_services.extend(result["services"])

        if "platforms" in result:
            detected_platforms.update(result["platforms"])

        if "genres" in result:
            detected_genres.update(result["genres"])

    # Step 3: Deduplicate and normalize
    # Deduplicate numeric tables by name
    seen_tables = set()
    unique_tables = []
    for table in all_numeric_tables:
        if table["name"] not in seen_tables:
            seen_tables.add(table["name"])
            unique_tables.append(table)

    # Deduplicate entities by id
    seen_entities = set()
    unique_entities = []
    for entity in all_entities:
        if entity["id"] not in seen_entities:
            seen_entities.add(entity["id"])
            unique_entities.append(entity)

    # Step 4: Derive tier
    tier = derive_tier(
        domains=all_domains,
        numeric_tables=unique_tables,
        services=all_services,
        raw_spec=raw_spec
    )

    # Step 5: Detect platforms if not found
    if not detected_platforms:
        detected_platforms = detect_platforms(raw_spec)
    platforms = list(detected_platforms)

    # Step 6: Detect genres if not found
    if not detected_genres:
        detected_genres = detect_genres(raw_spec)
    genres = list(detected_genres)

    # Step 7: Platform-specific extractions
    open_world_ir = None
    if "open_world" in genres or "open world" in raw_spec.lower():
        ow_result = await extract_with_llm(
            f"SPEC:\n{raw_spec}",
            OPEN_WORLD_EXTRACTION_PROMPT
        )
        if ow_result:
            # Filter to only expected fields
            ow_filtered = {k: v for k, v in ow_result.items() if k in ["map_size_km", "chunk_size_m", "biomes", "poi_types", "procedural", "fast_travel"]}
            open_world_ir = OpenWorldIR(**ow_filtered)

    rts_ir = None
    if "rts" in genres or "real-time strategy" in raw_spec.lower() or "real time strategy" in raw_spec.lower():
        rts_result = await extract_with_llm(
            f"SPEC:\n{raw_spec}",
            RTS_EXTRACTION_PROMPT
        )
        if rts_result:
            # Filter to only expected fields
            rts_filtered = {k: v for k, v in rts_result.items() if k in ["factions", "unit_types", "pathfinding_algo", "fog_of_war", "tech_tree_depth", "max_concurrent_units"]}
            rts_ir = RTSIR(**rts_filtered)

    roblox_ir = None
    if "roblox" in platforms:
        roblox_result = await extract_with_llm(
            f"SPEC:\n{raw_spec}",
            ROBLOX_EXTRACTION_PROMPT
        )
        if roblox_result:
            # Filter to only expected fields
            roblox_filtered = {k: v for k, v in roblox_result.items() if k in ["datastores", "remote_events", "remote_functions", "game_passes", "dev_products", "services_used"]}
            roblox_ir = RobloxIR(**roblox_filtered)

    # Step 8: Build GameSpecIR
    ir = GameSpecIR(
        tier=tier,
        platforms=platforms,
        genres=genres,
        domains=[DomainEntry(**d) for d in all_domains],
        numeric_tables=[NumericTable(**t) for t in unique_tables],
        entities=[EntityEntry(**e) for e in unique_entities],
        services=[ServiceEntry(**s) for s in all_services],
        roblox=roblox_ir,
        open_world=open_world_ir,
        rts=rts_ir,
    )

    # Step 9: Validate against schema
    validate(instance=ir.to_dict(), schema=GAME_SPEC_SCHEMA)

    return ir


def derive_tier(domains: list, numeric_tables: list, services: list, raw_spec: str) -> int:
    """Derive tier from domain count, numeric tables, services, and keywords."""
    spec_lower = raw_spec.lower()

    # Tier 4 signals
    tier4_keywords = [
        "thousands of players", "massive multiplayer", "mmo", "nation", "fleet",
        "mother ship", "40,000", "40000", "10,000", "10000", "celaris"
    ]
    if any(k in spec_lower for k in tier4_keywords) or len(services) >= 4:
        return 4

    # Tier 3 signals
    tier3_keywords = ["guild", "persistent world", "territory", "diplomacy", "coalition"]
    if any(k in spec_lower for k in tier3_keywords) or len(services) >= 3 or len(domains) >= 10:
        return 3

    # Tier 2 signals
    tier2_keywords = ["multiplayer", "co-op", "coop", "world server", "auth", "persistence"]
    if any(k in spec_lower for k in tier2_keywords) or len(services) >= 2:
        return 2

    # Tier 1 signals
    tier1_keywords = ["rpg", "progression", "inventory", "quest", "skill tree", "level up"]
    if any(k in spec_lower for k in tier1_keywords) or len(domains) >= 4:
        return 1

    # Tier 0 default
    return 0


def detect_platforms(raw_spec: str) -> set[str]:
    """Detect platforms from spec text."""
    spec_lower = raw_spec.lower()
    platforms = set()

    platform_keywords = {
        "roblox": ["roblox", "luau", "rbx", "rojo", "datastore", "remotefunction", "remoteevent"],
        "godot": ["godot", "gdscript", ".gd", "godot 4"],
        "phaser": ["phaser", "phaser 3", "javascript", "typescript", "phaser.js"],
        "pygame": ["pygame", "python", ".py"],
        "unity": ["unity", "c#", "csharp", ".cs", "unity3d"],
    }

    for platform, keywords in platform_keywords.items():
        if any(k in spec_lower for k in keywords):
            platforms.add(platform)

    # Default to phaser if nothing detected
    if not platforms:
        platforms.add("phaser")

    return platforms


def detect_genres(raw_spec: str) -> set[str]:
    """Detect genres from spec text."""
    spec_lower = raw_spec.lower()
    genres = set()

    genre_keywords = {
        "mmo": ["mmo", "mmorpg", "massive multiplayer"],
        "rts": ["rts", "real-time strategy", "real time strategy", "starcraft"],
        "open_world": ["open world", "open-world", "sandbox", "procedural world"],
        "rpg": ["rpg", "role playing", "role-playing", "character progression"],
        "shooter": ["shooter", "fps", "tps", "gunplay", "combat"],
        "platformer": ["platformer", "platform game", "flappy", "mario"],
        "tycoon": ["tycoon", "idle", "incremental", "simulator", "factory"],
        "space_mmo": ["space mmo", "space game", "spaceship", "fleet", "galaxy"],
        "survival": ["survival", "survive", "crafting", "base building"],
        "racing": ["racing", "racer", "driving", "kart"],
        "fighting": ["fighting", "fighter", "combo", "versus"],
    }

    for genre, keywords in genre_keywords.items():
        if any(k in spec_lower for k in keywords):
            genres.add(genre)

    # Default
    if not genres:
        genres.add("shooter")

    return genres


async def extract_from_file(spec_path: Path) -> GameSpecIR:
    """Extract GameSpecIR from a spec file."""
    text = spec_path.read_text(encoding="utf-8")
    return await extract_game_spec_ir(text, title=spec_path.stem)


# Synchronous wrapper for CLI usage
def extract_sync(spec_path: Path) -> GameSpecIR:
    """Synchronous extraction for CLI/testing."""
    import asyncio
    return asyncio.run(extract_from_file(spec_path))


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python spec_extractor.py <spec_file>")
        sys.exit(1)

    spec_file = Path(sys.argv[1])
    ir = extract_sync(spec_file)
    print(json.dumps(ir.to_dict(), indent=2))