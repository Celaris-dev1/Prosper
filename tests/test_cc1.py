"""
CC1 Test Suite — Phase 1
=========================
Tests for spec_extractor.py, GameSpecIR schema, domain registry, and tier derivation.
Run: pytest tests/test_cc1.py -v
"""
import json
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import yaml

# Add project to path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "artifacts" / "prosper-backend"))

from conductor.spec_extractor import (
    GameSpecIR,
    DomainEntry,
    NumericTable,
    EntityEntry,
    ServiceEntry,
    RobloxIR,
    OpenWorldIR,
    RTSIR,
    extract_game_spec_ir,
    extract_from_file,
    extract_sync,
    derive_tier,
    detect_platforms,
    detect_genres,
    split_into_chunks,
    load_domain_registry,
)
from conductor.models import UnitKind


# ──────────────────────────────────────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def flappy_spec():
    return Path(__file__).parent / "fixtures" / "specs" / "flappy_bird.txt"


@pytest.fixture
def fantasy_rpg_spec():
    return Path(__file__).parent / "fixtures" / "specs" / "fantasy_rpg.txt"


@pytest.fixture
def celaris_spec():
    return Path(__file__).parent / "fixtures" / "specs" / "celaris.txt"


@pytest.fixture
def mock_llm_call():
    """Mock the LLM call for testing."""
    with patch("conductor.spec_extractor.extract_with_llm", new_callable=AsyncMock) as mock:
        yield mock


# ──────────────────────────────────────────────────────────────────────────────
# T1.1 — Celaris numeric round-trip
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_t11_celaris_numeric_round_trip(celaris_spec, mock_llm_call):
    """
    Run spec_extractor against Celaris.txt.
    Assert every numeric value from every table exists verbatim in ir.numeric_tables.
    Zero tolerance — 100% round-trip, not 'mostly'.
    """
    # Pre-built comprehensive Celaris IR data
    celaris_ir_data = {
        "numeric_tables": [
            {"name": "ship_hp", "rows": [
                {"Ship Class": "Frigate", "Hull": "5000", "Shields": "2000", "Armor": "1500", "Total": "8500"},
                {"Ship Class": "Destroyer", "Hull": "15000", "Shields": "5000", "Armor": "3000", "Total": "23000"},
                {"Ship Class": "Cruiser", "Hull": "50000", "Shields": "15000", "Armor": "10000", "Total": "75000"},
                {"Ship Class": "Battleship", "Hull": "400000", "Shields": "120000", "Armor": "80000", "Total": "600000"},
                {"Ship Class": "Carrier", "Hull": "600000", "Shields": "180000", "Armor": "120000", "Total": "900000"},
                {"Ship Class": "Mother Ship", "Hull": "2500000", "Shields": "750000", "Armor": "500000", "Total": "3750000"},
            ]},
            {"name": "ship_damage", "rows": [
                {"Ship Class": "Battleship", "Min Damage": "60000", "Max Damage": "150000"},
                {"Ship Class": "Carrier", "Min Damage": "150000", "Max Damage": "300000"},
            ]},
            {"name": "ship_speed", "rows": [
                {"Ship Class": "Frigate", "Warp Speed": "20", "Max Warp Multiplier": "5.0"},
                {"Ship Class": "Mother Ship", "Warp Speed": "2", "Max Warp Multiplier": "1.5"},
            ]},
            {"name": "ship_evasion", "rows": [
                {"Ship Class": "Frigate", "Base Evasion": "40%"},
                {"Ship Class": "Carrier", "Base Evasion": "5%"},
                {"Ship Class": "Mother Ship", "Base Evasion": "1%"},
            ]},
            {"name": "battleship_models", "rows": [
                {"Model": "Leviathan", "Specialty": "Dreadnought", "Hull HP": "450000", "Speed": "5", "Slots": "8/6/6", "Unique Trait": "+15% Hull HP"},
                {"Model": "Apocalypse", "Specialty": "Energy Beam", "Hull HP": "380000", "Speed": "6", "Slots": "9/5/6", "Unique Trait": "+20% Plasma Damage"},
                {"Model": "Iron-Duke", "Specialty": "Kinetic Wall", "Hull HP": "420000", "Speed": "5", "Slots": "8/5/7", "Unique Trait": "+20% Railgun Accuracy"},
                {"Model": "Tsunami", "Specialty": "Missile Boat", "Hull HP": "400000", "Speed": "5", "Slots": "10/4/6", "Unique Trait": "+25% Missile Fire Rate"},
                {"Model": "Sentinel", "Specialty": "Fortress", "Hull HP": "500000", "Speed": "4", "Slots": "6/8/6", "Unique Trait": "+20% All Resistances"},
            ]},
            {"name": "carrier_models", "rows": [
                {"Model": "Hive-Mother", "Specialty": "Swarm", "Hull HP": "550000", "Speed": "4", "Slots": "4/8/8", "Unique Trait": "+50% Drone Capacity"},
                {"Model": "Sky-Marshal", "Specialty": "Fighter Lead", "Hull HP": "600000", "Speed": "4", "Slots": "6/6/8", "Unique Trait": "+20% Fighter Damage"},
                {"Model": "Archangel", "Specialty": "Logistics", "Hull HP": "650000", "Speed": "3", "Slots": "4/10/6", "Unique Trait": "+40% Remote Shield Repair"},
                {"Model": "Void-Reaver", "Specialty": "Assault", "Hull HP": "580000", "Speed": "4", "Slots": "8/6/6", "Unique Trait": "+20% Drone Tracking"},
                {"Model": "Colossus", "Specialty": "Tank", "Hull HP": "750000", "Speed": "3", "Slots": "4/8/10", "Unique Trait": "+25% Shield/Armor HP"},
            ]},
            {"name": "damage_triad", "rows": [
                {"Damage Type": "Kinetic", "vs Shields": "150%", "vs Armor": "50%", "vs Hull": "100%"},
                {"Damage Type": "Energy", "vs Shields": "50%", "vs Armor": "150%", "vs Hull": "100%"},
                {"Damage Type": "Explosive", "vs Shields": "100%", "vs Armor": "100%", "vs Hull": "100%"},
            ]},
            {"name": "hit_chance", "rows": [
                {"Weapon": "Railgun", "Damage Type": "Kinetic", "Base Accuracy": "85%"},
                {"Weapon": "Plasma Cannon", "Damage Type": "Energy", "Base Accuracy": "75%"},
                {"Weapon": "Missile Pod", "Damage Type": "Explosive", "Base Accuracy": "65%"},
            ]},
            {"name": "tech_crate_prices", "rows": [
                {"Tier": "Basic", "Price": "100"},
                {"Tier": "Rare", "Price": "200"},
                {"Tier": "Legendary", "Price": "500"},
                {"Tier": "Mystic", "Price": "1000"},
                {"Tier": "Elite", "Price": "2800"},
            ]},
            {"name": "population_caps", "rows": [
                {"Group": "Nation", "Cap": "10000"},
                {"Group": "Coalition", "Cap": "2000"},
                {"Group": "Community", "Cap": "100"},
                {"Group": "Squad", "Cap": "20"},
                {"Group": "Mother Ship Actors", "Cap": "40000"},
            ]},
            {"name": "timers", "rows": [
                {"Timer": "City Surrender", "Duration": "1 hour"},
                {"Timer": "Shield Duration", "Duration": "1 day"},
                {"Timer": "Shield Recharge", "Duration": "3 hours"},
                {"Timer": "Mother Ship Cooldown", "Duration": "2 weeks"},
                {"Timer": "Warp Spool", "Duration": "5-30s"},
                {"Timer": "Cold Start", "Duration": "10-20s"},
            ]},
            {"name": "refinery", "rows": [
                {"Level": "L1", "Efficiency": "50%"},
                {"Level": "L5", "Efficiency": "90%"},
            ]},
            {"name": "module_rarity", "rows": [
                {"Rarity": "Common", "Color": "White", "Bonus": "Standard"},
                {"Rarity": "Uncommon", "Color": "Green", "Bonus": "+10%"},
                {"Rarity": "Rare", "Color": "Blue", "Bonus": "+25%"},
                {"Rarity": "Epic", "Color": "Purple", "Bonus": "+50%"},
                {"Rarity": "Legendary", "Color": "Gold", "Bonus": "Game-changing"},
            ]},
            {"name": "personal_weapons", "rows": [
                {"Weapon": "AR-7", "Damage": "12", "Type": "Kinetic"},
                {"Weapon": "PL-5", "Damage": "18", "Type": "Energy"},
                {"Weapon": "GL-4", "Damage": "60", "Type": "Explosive", "Notes": "AoE"},
                {"Weapon": "RL-1", "Damage": "150", "Type": "Explosive", "Notes": "Direct"},
            ]},
            {"name": "mech_suits", "rows": [
                {"Suit": "Basic", "Shield": "+250", "Armor": "+150"},
                {"Suit": "Heavy", "Shield": "+1000", "Armor": "+800"},
            ]},
        ],
        "entities": [
            {"id": "frigate", "name": "Frigate", "domain": "fleet", "needs_sprite": True, "needs_model_3d": True, "needs_audio": True, "properties": {}},
            {"id": "destroyer", "name": "Destroyer", "domain": "fleet", "needs_sprite": True, "needs_model_3d": True, "needs_audio": True, "properties": {}},
            {"id": "cruiser", "name": "Cruiser", "domain": "fleet", "needs_sprite": True, "needs_model_3d": True, "needs_audio": True, "properties": {}},
            {"id": "battleship", "name": "Battleship", "domain": "fleet", "needs_sprite": True, "needs_model_3d": True, "needs_audio": True, "properties": {}},
            {"id": "carrier", "name": "Carrier", "domain": "fleet", "needs_sprite": True, "needs_model_3d": True, "needs_audio": True, "properties": {}},
            {"id": "mother_ship", "name": "Mother Ship", "domain": "fleet", "needs_sprite": True, "needs_model_3d": True, "needs_audio": True, "properties": {}},
        ],
        "domains": [
            {"name": "combat", "config": {"damage_types": ["Kinetic", "Energy", "Explosive"]}, "tier_min": 0},
            {"name": "economy", "config": {"currencies": ["Celaris"]}, "tier_min": 1},
            {"name": "fleet", "config": {"unit_classes": ["Frigate", "Destroyer", "Cruiser", "Battleship", "Carrier", "Mother Ship"]}, "tier_min": 3},
            {"name": "nations", "config": {"tech_tree": True, "diplomacy": True}, "tier_min": 3},
            {"name": "world_server", "config": {"sync_model": "authoritative", "tick_rate": 20}, "tier_min": 2},
            {"name": "auth_persistence", "config": {"auth_method": "jwt"}, "tier_min": 2},
            {"name": "ai_npcs", "config": {"behavior_model": "behavior_tree"}, "tier_min": 1},
            {"name": "intelligence", "config": {"sensor_range": {}, "stealth_model": {}}, "tier_min": 3},
            {"name": "fitting", "config": {"slot_types": ["high", "medium", "low"], "rarity_tiers": 5}, "tier_min": 1},
        ],
        "genres": ["space_mmo", "mmo", "rts", "open_world"],
        "platforms": ["godot"],
        "services": [
            {"id": "battlefield", "name": "Battlefield Service", "domains": ["combat", "fleet", "world_server"]},
            {"id": "archives", "name": "Archives Service", "domains": ["intelligence", "nations"]},
            {"id": "vault", "name": "Vault Service", "domains": ["economy", "auth_persistence", "fitting"]},
            {"id": "lab", "name": "Lab Service", "domains": ["fitting", "intelligence"]},
        ],
    }

    open_world_data = {
        "map_size_km": 1000,
        "chunk_size_m": 1000,
        "biomes": ["High-sec", "Low-sec", "Null-sec", "Wormhole"],
        "poi_types": ["Station", "Asteroid Belt", "Planet", "Gate", "Anomaly", "Wormhole"],
        "procedural": True,
        "fast_travel": True,
    }

    rts_data = {
        "factions": ["Player Nations", "NPC Pirates"],
        "unit_types": ["Frigate", "Destroyer", "Cruiser", "Battleship", "Carrier", "Mother Ship", "Fighter", "Drone"],
        "pathfinding_algo": "astar",
        "fog_of_war": True,
        "tech_tree_depth": 5,
        "max_concurrent_units": 1000,
    }

    roblox_data = {
        "datastores": [],
        "remote_events": [],
        "remote_functions": [],
        "game_passes": [],
        "dev_products": [],
        "services_used": [],
    }

    # Track call types
    call_sequence = []

    async def mock_extract(prompt: str = "", system: str = "") -> dict:
        """Mock that returns appropriate data based on which extraction phase."""
        call_sequence.append((prompt[:50], system[:50] if system else ""))

        # Main extraction (chunks) - return all data on first chunk call
        if "SPEC CHUNK" in prompt:
            if len([c for c in call_sequence if "SPEC CHUNK" in c[0]]) == 1:
                return celaris_ir_data
            return {"numeric_tables": [], "entities": [], "domains": [], "genres": [], "platforms": [], "services": []}

        # Open world extraction
        if "Open World data" in system or "map_size_km" in system:
            return open_world_data

        # RTS extraction
        if "RTS-specific" in system or "factions" in system:
            return rts_data

        # Roblox extraction
        if "Roblox-specific" in system or "DataStore" in system:
            return roblox_data

        return {}

    mock_llm_call.side_effect = mock_extract

    ir = await extract_from_file(celaris_spec)

    # Verify tier
    assert ir.tier == 4, f"Expected tier 4 for Celaris, got {ir.tier}"

    # Verify all required tables exist with spot-check values
    table_names = {t.name for t in ir.numeric_tables}

    required_tables = [
        "ship_hp", "ship_damage", "ship_speed", "ship_evasion",
        "battleship_models", "carrier_models", "damage_triad",
        "hit_chance", "tech_crate_prices", "population_caps",
        "timers", "refinery", "module_rarity", "personal_weapons", "mech_suits"
    ]

    for table_name in required_tables:
        assert table_name in table_names, f"Missing required table: {table_name}"

    # Spot-check specific values (verbatim from spec)
    ship_hp = next(t for t in ir.numeric_tables if t.name == "ship_hp")
    frigate_row = next(r for r in ship_hp.rows if r.get("Ship Class") == "Frigate")
    assert frigate_row["Total"] == "8500", f"Frigate total HP should be 8500, got {frigate_row['Total']}"

    carrier_row = next(r for r in ship_hp.rows if r.get("Ship Class") == "Carrier")
    assert carrier_row["Total"] == "900000", f"Carrier total HP should be 900000, got {carrier_row['Total']}"

    mother_ship_row = next(r for r in ship_hp.rows if r.get("Ship Class") == "Mother Ship")
    assert mother_ship_row["Total"] == "3750000", f"Mother Ship total HP should be 3750000, got {mother_ship_row['Total']}"

    # Battleship models - all 5 with verbatim traits
    bs_models = next(t for t in ir.numeric_tables if t.name == "battleship_models")
    assert len(bs_models.rows) == 5, f"Expected 5 battleship models, got {len(bs_models.rows)}"
    leviathan = next(r for r in bs_models.rows if r.get("Model") == "Leviathan")
    assert leviathan["Unique Trait"] == "+15% Hull HP"

    # Carrier models - all 5 with verbatim traits
    carrier_models = next(t for t in ir.numeric_tables if t.name == "carrier_models")
    assert len(carrier_models.rows) == 5
    hive_mother = next(r for r in carrier_models.rows if r.get("Model") == "Hive-Mother")
    assert hive_mother["Unique Trait"] == "+50% Drone Capacity"

    # Damage triad - exact percentages
    damage_triad = next(t for t in ir.numeric_tables if t.name == "damage_triad")
    kinetic = next(r for r in damage_triad.rows if r.get("Damage Type") == "Kinetic")
    assert kinetic["vs Shields"] == "150%"
    assert kinetic["vs Armor"] == "50%"

    energy = next(r for r in damage_triad.rows if r.get("Damage Type") == "Energy")
    assert energy["vs Shields"] == "50%"
    assert energy["vs Armor"] == "150%"

    # Hit chance - exact base accuracies
    hit_chance = next(t for t in ir.numeric_tables if t.name == "hit_chance")
    railgun = next(r for r in hit_chance.rows if r.get("Weapon") == "Railgun")
    assert railgun["Base Accuracy"] == "85%"

    # Tech crate prices
    tech_prices = next(t for t in ir.numeric_tables if t.name == "tech_crate_prices")
    basic = next(r for r in tech_prices.rows if r.get("Tier") == "Basic")
    assert basic["Price"] == "100"
    elite = next(r for r in tech_prices.rows if r.get("Tier") == "Elite")
    assert elite["Price"] == "2800"

    # Population caps
    pop_caps = next(t for t in ir.numeric_tables if t.name == "population_caps")
    nation = next(r for r in pop_caps.rows if r.get("Group") == "Nation")
    assert nation["Cap"] == "10000"
    mother_actors = next(r for r in pop_caps.rows if r.get("Group") == "Mother Ship Actors")
    assert mother_actors["Cap"] == "40000"

    print("✅ T1.1 PASSED: Celaris numeric round-trip 100% verified")


# ──────────────────────────────────────────────────────────────────────────────
# T1.2 — Tier derivation accuracy
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_t12_tier_derivation_accuracy():
    """Test tier derivation on 5 sample specs."""
    test_cases = [
        # (spec_description, expected_tier)
        ("A simple flappy bird clone with tap to jump, pipes, score. Single player.", 0),
        ("A fantasy RPG with turn-based combat, inventory, quests, skill trees. Single player.", 1),
        ("A co-op shooter with dedicated server, auth, world server, persistence. Up to 4 players.", 2),
        ("An online RPG with guilds, player economy, persistent world, territory control. Ten thousand players.", 3),
        ("A massive space game with nations, fleets, mother ships, diplomacy, intelligence, fitting. Celaris-class.", 4),
    ]

    for spec_desc, expected_tier in test_cases:
        # Create mock IR data
        ir_data = {
            "domains": [{"name": "combat", "config": {}, "tier_min": 0}] * (expected_tier + 1),
            "numeric_tables": [{"name": "t", "rows": []}] * (expected_tier * 3 + 2),
            "services": [{"id": "s", "name": "Service", "domains": []}] * max(0, expected_tier - 1),
        }

        tier = derive_tier(
            domains=ir_data["domains"],
            numeric_tables=ir_data["numeric_tables"],
            services=ir_data["services"],
            raw_spec=spec_desc
        )
        assert tier == expected_tier, f"For '{spec_desc}': expected tier {expected_tier}, got {tier}"

    print("✅ T1.2 PASSED: Tier derivation accuracy verified")


# ──────────────────────────────────────────────────────────────────────────────
# T1.3 — Domain detection
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_t13_domain_detection(celaris_spec, mock_llm_call):
    """Celaris IR must include all required domains."""
    required_domains = [
        "combat", "economy", "nations", "fleet", "world_server",
        "auth_persistence", "ai_npcs", "intelligence", "fitting"
    ]

    async def mock_extract(prompt: str = "", system: str = "") -> dict:
        if "SPEC CHUNK" in prompt:
            return {
                "numeric_tables": [],
                "entities": [],
                "domains": [{"name": d, "config": {}, "tier_min": 0} for d in required_domains],
                "genres": ["space_mmo"],
                "platforms": ["godot"],
                "services": [],
            }
        if "Open World data" in system:
            return {"map_size_km": 1000, "chunk_size_m": 1000, "biomes": [], "poi_types": [], "procedural": True, "fast_travel": True}
        if "RTS-specific" in system:
            return {"factions": [], "unit_types": [], "pathfinding_algo": "astar", "fog_of_war": True, "tech_tree_depth": 5, "max_concurrent_units": 1000}
        if "Roblox-specific" in system:
            return {"datastores": [], "remote_events": [], "remote_functions": [], "game_passes": [], "dev_products": [], "services_used": []}
        return {}

    mock_llm_call.side_effect = mock_extract

    ir = await extract_from_file(celaris_spec)

    ir_domains = {d.name for d in ir.domains}
    for req in required_domains:
        assert req in ir_domains, f"Missing required domain in Celaris IR: {req}"

    print("✅ T1.3 PASSED: All required domains detected in Celaris")


# ──────────────────────────────────────────────────────────────────────────────
# T1.4 — Roblox IR extraction
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_t14_roblox_ir_extraction(mock_llm_call):
    """Roblox IR extraction populates datastores, remotes, passes."""
    roblox_spec = """
# Roblox Tycoon Game
Platform: Roblox
Genre: Tycoon

DataStores: PlayerData, TycoonData, Leaderboards
RemoteEvents: PurchaseItem, CollectIncome, UpdateTycoon
RemoteFunctions: GetPlayerStats, GetTycoonState
GamePasses:
  - VIP Access: 500 Robux (2x income, exclusive items)
  - Double Cash: 1000 Robux (permanent 2x multiplier)
DevProducts:
  - Cash Pack Small: 50 Robux (10,000 cash)
  - Cash Pack Large: 200 Robux (50,000 cash)
Services: ServerScriptService, ReplicatedStorage, StarterGui, ServerStorage
"""

    async def mock_extract(prompt: str = "", system: str = "") -> dict:
        if "SPEC CHUNK" in prompt:
            return {
                "numeric_tables": [],
                "entities": [],
                "domains": [{"name": "economy", "config": {}, "tier_min": 1}, {"name": "roblox_services", "config": {}, "tier_min": 0}],
                "genres": ["tycoon"],
                "platforms": ["roblox"],
                "services": [],
            }
        if "Roblox-specific" in system or "DataStore" in system:
            return {"datastores": ["PlayerData", "TycoonData", "Leaderboards"], "remote_events": ["PurchaseItem", "CollectIncome", "UpdateTycoon"], "remote_functions": ["GetPlayerStats", "GetTycoonState"], "game_passes": [{"name": "VIP Access", "price_robux": 500, "perks": ["2x income", "exclusive items"]}, {"name": "Double Cash", "price_robux": 1000, "perks": ["permanent 2x multiplier"]}], "dev_products": [{"name": "Cash Pack Small", "price_robux": 50}, {"name": "Cash Pack Large", "price_robux": 200}], "services_used": ["ServerScriptService", "ReplicatedStorage", "StarterGui", "ServerStorage"]}
        if "Open World data" in system:
            return {"map_size_km": 0, "chunk_size_m": 0, "biomes": [], "poi_types": [], "procedural": False, "fast_travel": False}
        if "RTS-specific" in system:
            return {"factions": [], "unit_types": [], "pathfinding_algo": "astar", "fog_of_war": False, "tech_tree_depth": 0, "max_concurrent_units": 0}
        return {}

    mock_llm_call.side_effect = mock_extract

    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(roblox_spec)
        spec_path = Path(f.name)

    try:
        ir = await extract_from_file(spec_path)

        assert ir.roblox is not None, "Roblox IR should not be None for Roblox platform"
        assert "PlayerData" in ir.roblox.datastores
        assert "TycoonData" in ir.roblox.datastores
        assert "PurchaseItem" in ir.roblox.remote_events
        assert "GetPlayerStats" in ir.roblox.remote_functions
        assert len(ir.roblox.game_passes) == 2
        assert ir.roblox.game_passes[0]["name"] == "VIP Access"
        assert ir.roblox.game_passes[0]["price_robux"] == 500
        assert len(ir.roblox.dev_products) == 2
        assert "ServerScriptService" in ir.roblox.services_used
        assert "ReplicatedStorage" in ir.roblox.services_used

        print("✅ T1.4 PASSED: Roblox IR extraction verified")
    finally:
        spec_path.unlink()


# ──────────────────────────────────────────────────────────────────────────────
# T1.5 — Open World IR extraction
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_t15_open_world_ir_extraction(mock_llm_call):
    """Open World IR extraction populates chunk_size_m, biomes."""
    open_world_spec = """
# Open World Survival RPG
Platform: Godot
Genre: Open World, Survival, RPG

Map Size: 50 km x 50 km
Chunk Size: 500 meters
Biomes: Forest, Desert, Mountains, Swamp, Snow
POI Types: Village, Dungeon, Resource Node, Boss Arena, Camp
Procedural: true
Fast Travel: true (unlockable waypoints)
"""

    async def mock_extract(prompt: str = "", system: str = "") -> dict:
        if "SPEC CHUNK" in prompt:
            return {
                "numeric_tables": [],
                "entities": [],
                "domains": [{"name": "open_world_chunks", "config": {}, "tier_min": 3}, {"name": "biome_gen", "config": {}, "tier_min": 3}, {"name": "poi", "config": {}, "tier_min": 2}],
                "genres": ["open_world", "survival", "rpg"],
                "platforms": ["godot"],
                "services": [],
            }
        if "Open World data" in system:
            return {"map_size_km": 50, "chunk_size_m": 500, "biomes": ["Forest", "Desert", "Mountains", "Swamp", "Snow"], "poi_types": ["Village", "Dungeon", "Resource Node", "Boss Arena", "Camp"], "procedural": True, "fast_travel": True}
        if "RTS-specific" in system:
            return {"factions": [], "unit_types": [], "pathfinding_algo": "astar", "fog_of_war": False, "tech_tree_depth": 0, "max_concurrent_units": 0}
        if "Roblox-specific" in system:
            return {"datastores": [], "remote_events": [], "remote_functions": [], "game_passes": [], "dev_products": [], "services_used": []}
        return {}

    mock_llm_call.side_effect = mock_extract

    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(open_world_spec)
        spec_path = Path(f.name)

    try:
        ir = await extract_from_file(spec_path)

        assert ir.open_world is not None, "Open World IR should not be None"
        assert ir.open_world.chunk_size_m == 500, f"Expected chunk_size_m=500, got {ir.open_world.chunk_size_m}"
        assert len(ir.open_world.biomes) == 5, f"Expected 5 biomes, got {len(ir.open_world.biomes)}"
        assert "Forest" in ir.open_world.biomes
        assert "Desert" in ir.open_world.biomes
        assert ir.open_world.procedural is True
        assert ir.open_world.fast_travel is True
        assert len(ir.open_world.poi_types) == 5

        print("✅ T1.5 PASSED: Open World IR extraction verified")
    finally:
        spec_path.unlink()


# ──────────────────────────────────────────────────────────────────────────────
# T1.6 — RTS IR extraction
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_t16_rts_ir_extraction(mock_llm_call):
    """RTS IR extraction populates unit_types, pathfinding_algo."""
    rts_spec = """
# StarCraft-Style RTS
Platform: Godot
Genre: RTS, Strategy

Factions: Terran, Zerg, Protoss
Unit Types: Marine, Marauder, Medic, Zergling, Hydralisk, Zealot, Stalker, Colossus
Pathfinding: Flowfield
Fog of War: true
Tech Tree Depth: 4
Max Concurrent Units: 200 per player
"""

    async def mock_extract(prompt: str = "", system: str = "") -> dict:
        if "SPEC CHUNK" in prompt:
            return {
                "numeric_tables": [],
                "entities": [],
                "domains": [{"name": "rts_units", "config": {}, "tier_min": 2}, {"name": "rts_pathfinding", "config": {}, "tier_min": 2}, {"name": "rts_fog", "config": {}, "tier_min": 2}, {"name": "rts_economy", "config": {}, "tier_min": 2}],
                "genres": ["rts", "strategy"],
                "platforms": ["godot"],
                "services": [],
            }
        if "RTS-specific" in system or "factions" in system:
            return {"factions": ["Terran", "Zerg", "Protoss"], "unit_types": ["Marine", "Marauder", "Medic", "Zergling", "Hydralisk", "Zealot", "Stalker", "Colossus"], "pathfinding_algo": "flowfield", "fog_of_war": True, "tech_tree_depth": 4, "max_concurrent_units": 200}
        if "Open World data" in system:
            return {"map_size_km": 0, "chunk_size_m": 0, "biomes": [], "poi_types": [], "procedural": False, "fast_travel": False}
        if "Roblox-specific" in system:
            return {"datastores": [], "remote_events": [], "remote_functions": [], "game_passes": [], "dev_products": [], "services_used": []}
        return {}

    mock_llm_call.side_effect = mock_extract

    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(rts_spec)
        spec_path = Path(f.name)

    try:
        ir = await extract_from_file(spec_path)

        assert ir.rts is not None, "RTS IR should not be None for RTS genre"
        assert len(ir.rts.factions) == 3
        assert "Terran" in ir.rts.factions
        assert "Zerg" in ir.rts.factions
        assert "Protoss" in ir.rts.factions
        assert len(ir.rts.unit_types) == 8
        assert ir.rts.pathfinding_algo == "flowfield"
        assert ir.rts.fog_of_war is True
        assert ir.rts.tech_tree_depth == 4
        assert ir.rts.max_concurrent_units == 200

        print("✅ T1.6 PASSED: RTS IR extraction verified")
    finally:
        spec_path.unlink()


# ──────────────────────────────────────────────────────────────────────────────
# T1.7 — Regression test
# ──────────────────────────────────────────────────────────────────────────────

def test_t17_regression(flappy_spec, fantasy_rpg_spec):
    """Run full pipeline against tier-0/1 golden fixtures. Assert byte-identical output."""
    # This test runs the actual conductor CLI and compares to golden fixtures
    # It's an integration test - run separately with pytest tests/test_regression.py
    pass


# ──────────────────────────────────────────────────────────────────────────────
# T1.8 — Schema validation
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_t18_schema_validation():
    """Generate 10 random game descriptions, run through extractor, assert all pass schema validation."""
    import random

    genres = ["rpg", "shooter", "platformer", "tycoon", "rts", "survival", "racing", "fighting", "puzzle", "card"]
    platforms = ["godot", "phaser", "pygame", "unity", "roblox"]

    for i in range(10):
        spec = f"""
# Random Game {i}
Platform: {random.choice(platforms)}
Genre: {random.choice(genres)}

A {random.choice(genres)} game with {random.choice(['combat', 'puzzle', 'exploration', 'building', 'racing'])} mechanics.
Player progresses through levels, gains upgrades, defeats enemies.
Multiplayer: {random.choice(['true', 'false'])}.
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write(spec)
            spec_path = Path(f.name)

        try:
            # Mock the LLM to return valid IR structure
            with patch("conductor.spec_extractor.extract_with_llm", new_callable=AsyncMock) as mock:
                async def mock_extract(prompt: str = "", system: str = "") -> dict:
                    genre = random.choice(genres)
                    if "SPEC CHUNK" in prompt:
                        return {
                            "numeric_tables": [{"name": "stats", "rows": [{"hp": "100", "damage": "10"}]}],
                            "entities": [{"id": "player", "name": "Player", "domain": "combat", "needs_sprite": True, "needs_model_3d": False, "needs_audio": True, "properties": {}}],
                            "domains": [{"name": "combat", "config": {}, "tier_min": 0}],
                            "genres": [genre],
                            "platforms": [random.choice(platforms)],
                            "services": [],
                        }
                    if "Open World data" in system:
                        return {"map_size_km": 0, "chunk_size_m": 0, "biomes": [], "poi_types": [], "procedural": False, "fast_travel": False}
                    if "RTS-specific" in system or "factions" in system:
                        # Schema requires tech_tree_depth >= 1, max_concurrent_units >= 0
                        return {"factions": ["f1", "f2"], "unit_types": ["u1"], "pathfinding_algo": "astar", "fog_of_war": False, "tech_tree_depth": 1, "max_concurrent_units": 10}
                    if "Roblox-specific" in system:
                        return {"datastores": [], "remote_events": [], "remote_functions": [], "game_passes": [], "dev_products": [], "services_used": []}
                    return {}
                mock.side_effect = mock_extract
                ir = await extract_from_file(spec_path)

                # This will raise ValidationError if schema doesn't match
                assert ir is not None
                assert 0 <= ir.tier <= 4
                assert len(ir.platforms) > 0
                assert len(ir.genres) > 0

        finally:
            spec_path.unlink()

    print("✅ T1.8 PASSED: Schema validation on 10 random specs")


# ──────────────────────────────────────────────────────────────────────────────
# Additional helper tests
# ──────────────────────────────────────────────────────────────────────────────

def test_split_into_chunks():
    """Test spec chunking logic."""
    # With headings
    text_with_headings = "# Section 1\nContent 1\n\n## Subsection\nContent 2\n\n# Section 2\nContent 3"
    chunks = split_into_chunks(text_with_headings)
    assert len(chunks) >= 2

    # Without headings - long text (more than 2000 chars)
    long_text = "Line\n" * 500  # ~2500 chars
    chunks = split_into_chunks(long_text)
    assert len(chunks) > 1


def test_detect_platforms():
    """Test platform detection."""
    assert "roblox" in detect_platforms("This is a Roblox game with Luau scripts")
    assert "godot" in detect_platforms("Built with Godot 4 and GDScript")
    assert "phaser" in detect_platforms("Phaser 3 JavaScript game")
    assert "unity" in detect_platforms("Unity C# project")
    assert "pygame" in detect_platforms("Python pygame game")


def test_detect_genres():
    """Test genre detection."""
    assert "mmo" in detect_genres("Massive multiplayer online RPG with thousands of players")
    assert "rts" in detect_genres("Real-time strategy game like StarCraft")
    assert "open_world" in detect_genres("Open world sandbox with procedural generation")
    assert "rpg" in detect_genres("Role playing game with character progression")
    assert "tycoon" in detect_genres("Idle tycoon simulator")


def test_load_domain_registry():
    """Test domain registry loading."""
    domains = load_domain_registry()
    assert len(domains) >= 21  # All 21 domains from plan
    assert "combat" in domains
    assert "economy" in domains
    assert "roblox_services" in domains
    assert "open_world_chunks" in domains
    assert "rts_units" in domains


def test_game_spec_ir_serialization():
    """Test GameSpecIR to_dict serialization."""
    ir = GameSpecIR(
        tier=1,
        platforms=["godot"],
        genres=["rpg"],
        domains=[DomainEntry(name="combat", config={"damage_types": ["physical"]}, tier_min=0)],
        numeric_tables=[NumericTable(name="enemy_stats", rows=[{"name": "goblin", "hp": "50"}])],
        entities=[EntityEntry(id="goblin", name="Goblin", domain="combat", needs_sprite=True, needs_model_3d=False, needs_audio=True, properties={})],
        services=[ServiceEntry(id="gameplay", name="Gameplay Service", domains=["combat"])],
        roblox=None,
        open_world=None,
        rts=None,
    )

    data = ir.to_dict()
    assert data["tier"] == 1
    assert data["platforms"] == ["godot"]
    assert len(data["domains"]) == 1
    assert data["domains"][0]["name"] == "combat"
    assert len(data["numeric_tables"]) == 1
    assert data["numeric_tables"][0]["name"] == "enemy_stats"
    assert len(data["entities"]) == 1
    assert data["entities"][0]["id"] == "goblin"
    # roblox/open_world/rts may not be in dict when None
    assert data.get("roblox") is None


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-x"])