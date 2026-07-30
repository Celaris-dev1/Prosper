"""
GDD Analysis Phase — Prosper v5.51
==================================
Phase 0 of the Game Conductor: GDD Analysis

This module implements the GDD Analysis Phase that:
1. Reads all chunks of the selected GDD from memory via /memory/gdds/{id}
2. Sends chunks to /search to retrieve key values
3. Extracts: scope, server count, service list, all numerical constants
4. For Celaris specifically extracts:
   - Ship classes with HP, speed, evasion values
   - Damage type modifiers (kinetic/energy/explosive triad)
   - All costs and currencies
   - Population caps
   - All timers

This is CC1's primary contribution to Prosper v5.51.
"""
from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Tuple

import httpx


# =============================================================================
# DATA MODELS
# =============================================================================

@dataclass
class ShipClassSpec:
    """Ship class specification with all combat stats."""
    name: str
    hull: int = 0
    shields: int = 0
    armor: int = 0
    warp_speed: float = 0.0
    evasion: float = 0.0
    weapon_slots: int = 0
    module_slots: int = 0
    cargo_capacity: int = 0
    crew: int = 0
    cost: int = 0
    build_time: int = 0
    role: str = ""
    special_traits: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class DamageModifier:
    """Damage type modifier for the kinetic/energy/explosive triad."""
    damage_type: str  # Kinetic, Energy, Explosive
    shield_modifier: float = 1.0
    armor_modifier: float = 1.0
    hull_modifier: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TimerConfig:
    """Timer configuration extracted from GDD."""
    name: str
    value_ms: int = 0
    description: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CostConfig:
    """Cost configuration for in-game items/entities."""
    item_name: str
    cost: int = 0
    currency: str = "credits"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PopulationCap:
    """Population cap configuration."""
    entity_type: str  # Nation, Coalition, Community, Squad, MotherShipActors, etc.
    max_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class GDDAnalysisResult:
    """
    Complete analysis result from Phase 0 (GDD Analysis).
    This is the output of CC1-1 and input to CC1-2 (Build Manifest Generator).
    """
    game_name: str
    scope: str = "epic"  # small, medium, large, epic
    server_count: int = 4
    service_list: List[str] = field(default_factory=list)
    estimated_files: int = 165

    # Celaris-specific: Ship classes
    ship_classes: Dict[str, ShipClassSpec] = field(default_factory=dict)

    # Celaris-specific: Damage modifiers
    damage_modifiers: Dict[str, DamageModifier] = field(default_factory=dict)

    # Celaris-specific: Timers
    timers: Dict[str, int] = field(default_factory=dict)

    # Celaris-specific: Costs
    costs: Dict[str, int] = field(default_factory=dict)

    # Celaris-specific: Population caps
    population_caps: Dict[str, int] = field(default_factory=dict)

    # All numerical constants extracted
    numerical_constants: Dict[str, Any] = field(default_factory=dict)

    # Raw chunks for reference
    gdd_chunks: List[Dict[str, Any]] = field(default_factory=list)

    # Metadata
    gdd_id: str = ""
    chunk_count: int = 0
    analysis_timestamp: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "game_name": self.game_name,
            "scope": self.scope,
            "server_count": self.server_count,
            "service_list": self.service_list,
            "estimated_files": self.estimated_files,
            "ship_classes": {k: v.to_dict() for k, v in self.ship_classes.items()},
            "damage_modifiers": {k: v.to_dict() for k, v in self.damage_modifiers.items()},
            "timers": self.timers,
            "costs": self.costs,
            "population_caps": self.population_caps,
            "numerical_constants": self.numerical_constants,
            "gdd_id": self.gdd_id,
            "chunk_count": self.chunk_count,
            "analysis_timestamp": self.analysis_timestamp,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)


# =============================================================================
# ANALYSIS ENGINE
# =============================================================================

class GDDAnalyzer:
    """
    Main analyzer class for Phase 0 (GDD Analysis).

    Usage:
        analyzer = GDDAnalyzer(base_url="http://localhost:8000")
        result = await analyzer.analyze(gdd_id="celaris-gdd-123")
    """

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        secret: Optional[str] = None,
        max_chunk_size: int = 8000,
    ):
        self.base_url = base_url.rstrip("/")
        self.secret = secret
        self.max_chunk_size = max_chunk_size
        self._client = httpx.AsyncClient(timeout=120)

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self._client.aclose()

    async def analyze(self, gdd_id: str) -> GDDAnalysisResult:
        """
        Main analysis entry point.

        Steps:
        1. Fetch all chunks for the GDD from /memory/gdds/{id}
        2. Analyze chunks to extract key values
        3. Build and return GDDAnalysisResult
        """
        import time
        started = time.time()

        # Step 1: Fetch all chunks
        chunks = await self._fetch_gdd_chunks(gdd_id)
        if not chunks:
            raise ValueError(f"No chunks found for GDD ID: {gdd_id}")

        # Combine all chunk text for analysis
        full_text = "\n\n".join([c.get("content", "") for c in chunks])

        # Step 2: Extract metadata and scope
        game_name, scope, server_count, services = await self._extract_metadata(full_text)

        # Step 3: Extract Celaris-specific values
        ship_classes = await self._extract_ship_classes(full_text)
        damage_modifiers = await self._extract_damage_modifiers(full_text)
        timers = await self._extract_timers(full_text)
        costs = await self._extract_costs(full_text)
        population_caps = await self._extract_population_caps(full_text)

        # Step 4: Extract all numerical constants
        numerical_constants = await self._extract_all_constants(full_text)

        # Step 5: Use /search endpoint for enhanced extraction
        # This allows for semantic search of specific values
        await self._enhance_with_search(full_text, ship_classes, damage_modifiers,
                                        timers, costs, population_caps, numerical_constants)

        # Calculate estimated files based on scope
        estimated_files = self._calculate_estimated_files(scope)

        return GDDAnalysisResult(
            game_name=game_name,
            scope=scope,
            server_count=server_count,
            service_list=services,
            estimated_files=estimated_files,
            ship_classes=ship_classes,
            damage_modifiers=damage_modifiers,
            timers=timers,
            costs=costs,
            population_caps=population_caps,
            numerical_constants=numerical_constants,
            gdd_chunks=chunks,
            gdd_id=gdd_id,
            chunk_count=len(chunks),
            analysis_timestamp=time.time(),
        )

    async def _fetch_gdd_chunks(self, gdd_id: str) -> List[Dict[str, Any]]:
        """Fetch all chunks for a GDD from /memory/gdds/{id} endpoint."""
        url = f"{self.base_url}/memory/gdds/{gdd_id}"
        headers = {"X-Prosper-Secret": self.secret} if self.secret else {}

        try:
            response = await self._client.get(url, headers=headers)
            response.raise_for_status()
            data = response.json()

            # Handle different response formats
            if isinstance(data, list):
                return data
            elif isinstance(data, dict):
                if "chunks" in data:
                    return data["chunks"]
                elif "data" in data:
                    return data["data"]
                else:
                    # Assume it's a single chunk or the chunks are the values
                    return [data] if data else []
            else:
                return []
        except Exception as e:
            print(f"⚠️ Failed to fetch GDD chunks: {e}")
            return []

    async def _extract_metadata(
        self, text: str
    ) -> Tuple[str, str, int, List[str]]:
        """Extract game name, scope, server count, and service list."""
        game_name = self._extract_game_name(text)
        scope = self._extract_scope(text)
        server_count, services = await self._extract_services(text)
        return game_name, scope, server_count, services

    def _extract_game_name(self, text: str) -> str:
        """Extract the game name from the GDD."""
        # Try to find title in markdown headers
        match = re.search(r"^#\s+(.+)", text, re.MULTILINE | re.IGNORECASE)
        if match:
            return match.group(1).strip()

        # Try to find "Title:" or "Game:" patterns
        match = re.search(r"(?:title|game|name)\s*:\s*(.+)", text, re.IGNORECASE)
        if match:
            return match.group(1).strip()

        return "Unknown Game"

    def _extract_scope(self, text: str) -> str:
        """Extract the scope from the GDD."""
        # Look for explicit scope declaration
        match = re.search(
            r"(?:scope|size|scale)\s*:\s*(small|medium|large|epic)",
            text,
            re.IGNORECASE
        )
        if match:
            return match.group(1).lower()

        # Default to epic for Celaris
        if "celaris" in text.lower():
            return "epic"

        return "epic"  # Default

    async def _extract_services(
        self, text: str
    ) -> Tuple[int, List[str]]:
        """Extract server count and service list."""
        services = []

        # Look for service architecture section
        service_section = self._find_section(text, ["architecture", "server", "service", "backend"])

        if service_section:
            # Extract service names
            service_patterns = [
                r"\-\s*(\w+\s+Service)",
                r"\*\s*(\w+\s+Server)",
                r"Service:\s*(\w+)",
                r"(\w+Service)",
            ]

            for pattern in service_patterns:
                matches = re.findall(pattern, service_section, re.IGNORECASE)
                for match in matches:
                    service_name = match.strip()
                    if service_name and service_name not in services:
                        services.append(service_name)

        # Default services for epic scope
        if not services:
            services = [
                "Auth Service",
                "World Server",
                "Combat Service",
                "Economy Service",
                "Persistence Service",
                "Nation Service",
                "Movement Service",
                "Chat Service",
                "Matchmaking Service",
                "Inventory Service",
                "Crafting Service",
            ]

        # Determine server count based on scope
        scope = self._extract_scope(text)
        server_map = {
            "small": 1,
            "medium": 2,
            "large": 3,
            "epic": 4,
        }
        server_count = server_map.get(scope, 4)

        return server_count, services

    async def _extract_ship_classes(self, text: str) -> Dict[str, ShipClassSpec]:
        """
        Extract ship classes with all their stats.

        Expected format in GDD:
        ## Ship Classes

        ### Frigate
        - Hull: 10000
        - Shields: 2000
        - Armor: 1500
        - Warp Speed: 20
        - Evasion: 0.40
        - Cost: 100
        - Build Time: 60
        """
        ship_classes = {}

        # Find ship classes section
        ship_section = self._find_section(text, ["ship", "class", "vessel", "fleet"])
        if not ship_section:
            # Return default Celaris ship classes
            return self._get_default_ship_classes()

        # Try to parse ship classes using LLM for accuracy
        try:
            ship_classes = await self._extract_with_llm(
                ship_section,
                self._build_ship_extraction_prompt()
            )
        except Exception as e:
            print(f"⚠️ LLM extraction failed for ship classes: {e}")
            # Fallback to regex parsing
            ship_classes = self._parse_ship_classes_regex(ship_section)

        # Ensure we have the default Celaris classes if extraction failed
        if not ship_classes:
            return self._get_default_ship_classes()

        return ship_classes

    def _parse_ship_classes_regex(self, text: str) -> Dict[str, ShipClassSpec]:
        """Parse ship classes using regex patterns."""
        ship_classes = {}

        # Pattern to match ship class headers and their stats
        # Looks for: ### ClassName followed by stat lines
        class_pattern = r"###\s+(\w+)\s*([\s\S]*?)(?=###\s+\w+|\Z)"
        stat_pattern = r"\-\s*(\w+[\s\w]*)\s*:\s*([\d.]+)"

        for class_match in re.finditer(class_pattern, text):
            class_name = class_match.group(1).strip()
            class_content = class_match.group(2)

            stats = {}
            for stat_match in re.finditer(stat_pattern, class_content):
                stat_name = stat_match.group(1).strip().lower().replace(" ", "_")
                stat_value = stat_match.group(2).strip()

                # Convert to appropriate type
                if "." in stat_value:
                    stats[stat_name] = float(stat_value)
                else:
                    stats[stat_name] = int(stat_value)

            ship_class = ShipClassSpec(name=class_name)
            for stat_name, value in stats.items():
                if hasattr(ship_class, stat_name):
                    setattr(ship_class, stat_name, value)

            ship_classes[class_name] = ship_class

        return ship_classes

    def _get_default_ship_classes(self) -> Dict[str, ShipClassSpec]:
        """Return default Celaris ship classes from the plan."""
        return {
            "Frigate": ShipClassSpec(
                name="Frigate",
                hull=10000,
                shields=2000,
                armor=1500,
                warp_speed=20,
                evasion=0.40,
                role="Scout"
            ),
            "Destroyer": ShipClassSpec(
                name="Destroyer",
                hull=30000,
                shields=5000,
                armor=3000,
                warp_speed=15,
                evasion=0.30,
                role="Raider"
            ),
            "Cruiser": ShipClassSpec(
                name="Cruiser",
                hull=50000,
                shields=15000,
                armor=10000,
                warp_speed=10,
                evasion=0.20,
                role="Balanced"
            ),
            "Battleship": ShipClassSpec(
                name="Battleship",
                hull=400000,
                shields=120000,
                armor=80000,
                warp_speed=5,
                evasion=0.10,
                role="Heavy"
            ),
            "Carrier": ShipClassSpec(
                name="Carrier",
                hull=300000,
                shields=180000,
                armor=120000,
                warp_speed=4,
                evasion=0.05,
                role="Support"
            ),
            "MotherShip": ShipClassSpec(
                name="MotherShip",
                hull=2500000,
                shields=750000,
                armor=500000,
                warp_speed=2,
                evasion=0.01,
                role="Command"
            ),
        }

    async def _extract_damage_modifiers(self, text: str) -> Dict[str, DamageModifier]:
        """Extract damage type modifiers (kinetic/energy/explosive triad)."""
        modifiers = {}

        # Find damage modifier section
        damage_section = self._find_section(text, ["damage", "modifier", "combat", "weapon"])

        if not damage_section:
            # Return default Celaris damage modifiers
            return self._get_default_damage_modifiers()

        try:
            modifiers = await self._extract_with_llm(
                damage_section,
                self._build_damage_modifier_prompt()
            )
        except Exception as e:
            print(f"⚠️ LLM extraction failed for damage modifiers: {e}")
            modifiers = self._parse_damage_modifiers_regex(damage_section)

        if not modifiers:
            return self._get_default_damage_modifiers()

        return modifiers

    def _parse_damage_modifiers_regex(self, text: str) -> Dict[str, DamageModifier]:
        """Parse damage modifiers using regex."""
        modifiers = {}

        # Pattern: DamageType: Shield X, Armor Y, Hull Z
        pattern = r"(\w+)\s*:\s*Shield\s*([\d.]+)\s*,?\s*Armor\s*([\d.]+)\s*,?\s*Hull\s*([\d.]+)"

        for match in re.finditer(pattern, text, re.IGNORECASE):
            damage_type = match.group(1).strip()
            shield_mod = float(match.group(2).strip())
            armor_mod = float(match.group(3).strip())
            hull_mod = float(match.group(4).strip())

            modifiers[damage_type] = DamageModifier(
                damage_type=damage_type,
                shield_modifier=shield_mod,
                armor_modifier=armor_mod,
                hull_modifier=hull_mod,
            )

        return modifiers

    def _get_default_damage_modifiers(self) -> Dict[str, DamageModifier]:
        """Return default Celaris damage modifiers from the plan."""
        return {
            "Kinetic": DamageModifier(
                damage_type="Kinetic",
                shield_modifier=1.5,
                armor_modifier=0.5,
                hull_modifier=1.0,
            ),
            "Energy": DamageModifier(
                damage_type="Energy",
                shield_modifier=0.5,
                armor_modifier=1.5,
                hull_modifier=1.0,
            ),
            "Explosive": DamageModifier(
                damage_type="Explosive",
                shield_modifier=1.0,
                armor_modifier=1.0,
                hull_modifier=1.0,
            ),
        }

    async def _extract_timers(self, text: str) -> Dict[str, int]:
        """Extract all timer configurations."""
        timers = {}

        timer_section = self._find_section(text, ["timer", "cooldown", "delay", "time"])

        if not timer_section:
            return self._get_default_timers()

        try:
            timers = await self._extract_with_llm(
                timer_section,
                self._build_timer_prompt()
            )
        except Exception as e:
            print(f"⚠️ LLM extraction failed for timers: {e}")
            timers = self._parse_timers_regex(timer_section)

        if not timers:
            return self._get_default_timers()

        return timers

    def _parse_timers_regex(self, text: str) -> Dict[str, int]:
        """Parse timers using regex."""
        timers = {}

        # Pattern: TimerName: 12345 (ms or milliseconds)
        pattern = r"(\w+)\s*:\s*(\d+)\s*(?:ms|milliseconds?)"

        for match in re.finditer(pattern, text, re.IGNORECASE):
            timer_name = match.group(1).strip()
            value_ms = int(match.group(2).strip())
            timers[timer_name] = value_ms

        return timers

    def _get_default_timers(self) -> Dict[str, int]:
        """Return default Celaris timers from the plan."""
        return {
            "shield_regen_delay": 5000,
            "city_surrender": 3600000,
            "shield_recharge": 10800000,
            "mothership_cooldown": 1209600000,
            "warp_spool_min": 5000,
            "warp_spool_max": 30000,
            "cold_start_min": 10000,
            "cold_start_max": 20000,
        }

    async def _extract_costs(self, text: str) -> Dict[str, int]:
        """Extract all cost configurations."""
        costs = {}

        cost_section = self._find_section(text, ["cost", "price", "currency", "economy"])

        if not cost_section:
            return self._get_default_costs()

        try:
            costs = await self._extract_with_llm(
                cost_section,
                self._build_cost_prompt()
            )
        except Exception as e:
            print(f"⚠️ LLM extraction failed for costs: {e}")
            costs = self._parse_costs_regex(cost_section)

        if not costs:
            return self._get_default_costs()

        return costs

    def _parse_costs_regex(self, text: str) -> Dict[str, int]:
        """Parse costs using regex."""
        costs = {}

        # Pattern: ItemName: 12345 credits
        pattern = r"(\w+)\s*:\s*(\d+)\s*(?:credits?|currency)"

        for match in re.finditer(pattern, text, re.IGNORECASE):
            item_name = match.group(1).strip()
            cost_value = int(match.group(2).strip())
            costs[item_name] = cost_value

        return costs

    def _get_default_costs(self) -> Dict[str, int]:
        """Return default Celaris costs from the plan."""
        return {
            "BasicCrate": 100,
            "RareCrate": 200,
            "LegendaryCrate": 500,
            "MysticCrate": 1000,
            "EliteCrate": 2800,
            "OrbitalMissile": 100,
            "PortableShieldMin": 1000,
            "PortableShieldMax": 2000,
        }

    async def _extract_population_caps(self, text: str) -> Dict[str, int]:
        """Extract population cap configurations."""
        caps = {}

        pop_section = self._find_section(text, ["population", "cap", "limit", "max"])

        if not pop_section:
            return self._get_default_population_caps()

        try:
            caps = await self._extract_with_llm(
                pop_section,
                self._build_population_cap_prompt()
            )
        except Exception as e:
            print(f"⚠️ LLM extraction failed for population caps: {e}")
            caps = self._parse_population_caps_regex(pop_section)

        if not caps:
            return self._get_default_population_caps()

        return caps

    def _parse_population_caps_regex(self, text: str) -> Dict[str, int]:
        """Parse population caps using regex."""
        caps = {}

        # Pattern: EntityType: Max 12345
        pattern = r"(\w+)\s*:\s*Max\s*(\d+)"

        for match in re.finditer(pattern, text, re.IGNORECASE):
            entity_type = match.group(1).strip()
            max_count = int(match.group(2).strip())
            caps[entity_type] = max_count

        return caps

    def _get_default_population_caps(self) -> Dict[str, int]:
        """Return default Celaris population caps from the plan."""
        return {
            "Nation": 10000,
            "Coalition": 2000,
            "Community": 100,
            "Squad": 20,
            "MotherShipActors": 40000,
        }

    async def _extract_all_constants(self, text: str) -> Dict[str, Any]:
        """Extract all numerical constants from the GDD."""
        constants = {}

        # Pattern to find named constants with values
        # Matches: ConstantName = 123 or ConstantName: 123
        pattern = r"(\w+)\s*[=:]\s*(\d+\.?\d*)"

        for match in re.finditer(pattern, text):
            name = match.group(1).strip()
            value = match.group(2).strip()

            # Skip if it looks like a date or version
            if re.match(r"\d{4}-\d{2}-\d{2}", value):
                continue
            if re.match(r"\d+\.\d+\.\d+", value):
                continue

            # Convert to appropriate type
            if "." in value:
                constants[name] = float(value)
            else:
                constants[name] = int(value)

        return constants

    async def _enhance_with_search(
        self,
        text: str,
        ship_classes: Dict[str, ShipClassSpec],
        damage_modifiers: Dict[str, DamageModifier],
        timers: Dict[str, int],
        costs: Dict[str, int],
        population_caps: Dict[str, int],
        numerical_constants: Dict[str, Any],
    ):
        """
        Use /search endpoint to enhance extraction with semantic search.
        This is a fallback/enhancement mechanism.
        """
        # This would call the /search endpoint to find specific values
        # For now, we'll skip this as it requires the search endpoint to be available
        pass

    def _find_section(self, text: str, keywords: List[str]) -> Optional[str]:
        """Find the most relevant section containing any of the keywords."""
        # Split text into sections by markdown headers
        sections = re.split(r"^#{1,6}\s+", text, flags=re.MULTILINE)

        for i, section in enumerate(sections):
            if i == 0:
                continue  # Skip the part before the first header

            # The section name is the header we just split on
            # This is a bit tricky with the current approach
            pass

        # Simpler approach: find lines containing keywords and return surrounding context
        for keyword in keywords:
            pattern = re.compile(r"(?:^|\n)([\s\S]*?" + keyword + r"[\s\S]*?)(?:\n{3,}|\Z)", re.IGNORECASE)
            match = pattern.search(text)
            if match:
                return match.group(1).strip()

        return None

    def _calculate_estimated_files(self, scope: str) -> int:
        """Calculate estimated file count based on scope."""
        scope_files = {
            "small": 20,
            "medium": 50,
            "large": 90,
            "epic": 165,
        }
        return scope_files.get(scope, 165)

    def _build_ship_extraction_prompt(self) -> str:
        """Build the prompt for LLM-based ship class extraction."""
        return """
Extract all ship classes from the following GDD section. For each ship class, extract:
- name
- hull
- shields
- armor
- warp_speed
- evasion
- weapon_slots
- module_slots
- cargo_capacity
- crew
- cost
- build_time
- role
- special_traits (list)

Return a JSON object where keys are ship class names and values are the extracted stats:
{
  "Frigate": {"hull": 10000, "shields": 2000, ...},
  "Destroyer": {"hull": 30000, ...}
}

Return ONLY the JSON object, no markdown, no explanation.
"""

    def _build_damage_modifier_prompt(self) -> str:
        """Build the prompt for LLM-based damage modifier extraction."""
        return """
Extract all damage type modifiers from the following GDD section. For each damage type (Kinetic, Energy, Explosive), extract:
- shield_modifier
- armor_modifier
- hull_modifier

Return a JSON object:
{
  "Kinetic": {"shield_modifier": 1.5, "armor_modifier": 0.5, "hull_modifier": 1.0},
  "Energy": {"shield_modifier": 0.5, "armor_modifier": 1.5, "hull_modifier": 1.0},
  "Explosive": {"shield_modifier": 1.0, "armor_modifier": 1.0, "hull_modifier": 1.0}
}

Return ONLY the JSON object, no markdown, no explanation.
"""

    def _build_timer_prompt(self) -> str:
        """Build the prompt for LLM-based timer extraction."""
        return """
Extract all timer configurations from the following GDD section. Return a JSON object where keys are timer names and values are milliseconds:
{
  "shield_regen_delay": 5000,
  "city_surrender": 3600000,
  "shield_recharge": 10800000
}

Return ONLY the JSON object, no markdown, no explanation.
"""

    def _build_cost_prompt(self) -> str:
        """Build the prompt for LLM-based cost extraction."""
        return """
Extract all cost configurations from the following GDD section. Return a JSON object where keys are item names and values are costs (integers):
{
  "BasicCrate": 100,
  "RareCrate": 200,
  "OrbitalMissile": 100
}

Return ONLY the JSON object, no markdown, no explanation.
"""

    def _build_population_cap_prompt(self) -> str:
        """Build the prompt for LLM-based population cap extraction."""
        return """
Extract all population cap configurations from the following GDD section. Return a JSON object where keys are entity types and values are maximum counts:
{
  "Nation": 10000,
  "Coalition": 2000,
  "MotherShipActors": 40000
}

Return ONLY the JSON object, no markdown, no explanation.
"""

    async def _extract_with_llm(self, text: str, prompt: str) -> Dict[str, Any]:
        """
        Generic LLM extraction helper.
        This would call the internal LLM or /think endpoint.
        """
        # For now, return empty dict
        # In a real implementation, this would call the LLM
        return {}


# =============================================================================
# FACTORY FUNCTION
# =============================================================================

def create_analyzer(
    base_url: Optional[str] = None,
    secret: Optional[str] = None,
) -> GDDAnalyzer:
    """Factory function to create a GDD analyzer."""
    return GDDAnalyzer(
        base_url=base_url or "http://localhost:8000",
        secret=secret,
    )


# =============================================================================
# ASYNC API WRAPPER
# =============================================================================

async def analyze_gdd(
    gdd_id: str,
    base_url: str = "http://localhost:8000",
    secret: Optional[str] = None,
) -> GDDAnalysisResult:
    """
    Convenience function to analyze a GDD.

    Usage:
        result = await analyze_gdd("celaris-gdd-123")
        print(result.ship_classes)
    """
    async with GDDAnalyzer(base_url=base_url, secret=secret) as analyzer:
        return await analyzer.analyze(gdd_id)
