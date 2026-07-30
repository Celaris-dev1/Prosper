"""
core/gdd_parser.py
==================
GDD Ingestor — parses any game design document into a structured GDDBuildSpec.
Uses the Puter sidecar LLM. Genre is auto-detected then refined by LLM extraction.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import httpx

from core.game_genre_profile import GameGenreProfile, profile_from_gdd


# ── Data model ───────────────────────────────────────────────────────────────

@dataclass
class ShipClass:
    name: str
    role: str
    hp: int = 0
    shield: int = 0
    armor: int = 0
    speed: float = 0.0
    cargo: int = 0
    crew: int = 0
    weapon_slots: int = 0
    module_slots: int = 0
    special_traits: List[str] = field(default_factory=list)
    variants: List[str] = field(default_factory=list)


@dataclass
class CombatFormula:
    name: str
    expression: str
    variables: Dict[str, str] = field(default_factory=dict)
    range_min: Optional[float] = None
    range_max: Optional[float] = None
    notes: str = ""


@dataclass
class EconomyRule:
    name: str
    value: Any
    unit: str = ""
    notes: str = ""


@dataclass
class ServerService:
    name: str
    responsibilities: List[str] = field(default_factory=list)
    db_type: str = "sqlite"
    framework: str = "fastapi"
    port: int = 8000
    dependencies: List[str] = field(default_factory=list)


@dataclass
class UIScreen:
    name: str
    route: str
    components: List[str] = field(default_factory=list)
    websocket_events: List[str] = field(default_factory=list)
    store_slices: List[str] = field(default_factory=list)


@dataclass
class GDDBuildSpec:
    title: str
    genre: str
    description: str
    genre_profile: Optional[GameGenreProfile] = None
    platform: str = ""

    ship_classes: List[ShipClass] = field(default_factory=list)
    unit_classes: List[dict] = field(default_factory=list)          # fantasy: warrior, mage…
    item_types: List[dict] = field(default_factory=list)

    combat_formulas: List[CombatFormula] = field(default_factory=list)
    economy_rules: List[EconomyRule] = field(default_factory=list)
    progression_rules: List[EconomyRule] = field(default_factory=list)

    server_services: List[ServerService] = field(default_factory=list)
    ui_screens: List[UIScreen] = field(default_factory=list)

    faction_caps: Dict[str, Any] = field(default_factory=dict)
    world_rules: Dict[str, Any] = field(default_factory=dict)
    raw_sections: Dict[str, str] = field(default_factory=dict)

    max_players: int = 1000
    tick_rate_ms: int = 100
    uses_websocket: bool = True

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "genre": self.genre,
            "description": self.description,
            "genre_profile": self.genre_profile.to_conductor_context() if self.genre_profile else {},
            "ship_classes": [vars(s) for s in self.ship_classes],
            "unit_classes": self.unit_classes,
            "item_types": self.item_types,
            "combat_formulas": [vars(c) for c in self.combat_formulas],
            "economy_rules": [vars(e) for e in self.economy_rules],
            "progression_rules": [vars(p) for p in self.progression_rules],
            "server_services": [vars(s) for s in self.server_services],
            "ui_screens": [vars(u) for u in self.ui_screens],
            "faction_caps": self.faction_caps,
            "world_rules": self.world_rules,
            "max_players": self.max_players,
            "tick_rate_ms": self.tick_rate_ms,
            "uses_websocket": self.uses_websocket,
            "raw_sections": {k: v[:500] for k, v in self.raw_sections.items()},
        }


# ── Section splitter ─────────────────────────────────────────────────────────

def split_sections(text: str) -> Dict[str, str]:
    """Split markdown/text into named sections by heading."""
    sections: Dict[str, str] = {"__root__": ""}
    current = "__root__"
    for line in text.splitlines():
        m = re.match(r"^#{1,3}\s+(.+)", line)
        if m:
            current = m.group(1).strip().lower().replace(" ", "_")
            sections[current] = ""
        else:
            sections[current] = sections.get(current, "") + line + "\n"
    return sections


# ── LLM helpers ──────────────────────────────────────────────────────────────

async def _call_llm(system: str, user: str, model: str = "gpt-5.4-nano", max_tokens: int = 4096) -> str:
    """Use the main Prosper LLM pipeline (with fallback chain) for GDD extraction."""
    from core.llm import llm_call
    try:
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        result = await llm_call(
            prompt=messages,
            system=None,  # already in messages
            mode="research",
            max_tokens=max_tokens,
            json_mode=False,
        )
        return result
    except Exception as e:
        return f'{{"error": "{e}"}}'


def _extract_json(text: str) -> dict:
    text = text.strip()
    start = text.find("{")
    end = text.rfind("}") + 1
    if start == -1:
        return {}
    try:
        return json.loads(text[start:end])
    except json.JSONDecodeError:
        try:
            import ast
            return ast.literal_eval(text[start:end])
        except Exception:
            return {}


# ── Core extraction ──────────────────────────────────────────────────────────

_EXTRACT_SYSTEM = """You are a game design document parser.
Extract structured data from the GDD section and return ONLY valid JSON.
No prose, no markdown fences, just the JSON object.
If a field is not in the document, use null or an empty list."""


async def _extract_combat(section_text: str) -> List[CombatFormula]:
    prompt = f"""Extract ALL combat formulas from this GDD section.
Return JSON: {{"formulas": [{{"name": str, "expression": str, "variables": {{}}, "range_min": num|null, "range_max": num|null, "notes": str}}]}}

Section:
{section_text[:4000]}"""
    raw = await _call_llm(_EXTRACT_SYSTEM, prompt)
    data = _extract_json(raw)
    formulas = []
    for f in data.get("formulas", []):
        formulas.append(CombatFormula(
            name=f.get("name", "unnamed"),
            expression=f.get("expression", ""),
            variables=f.get("variables", {}),
            range_min=f.get("range_min"),
            range_max=f.get("range_max"),
            notes=f.get("notes", ""),
        ))
    return formulas


async def _extract_economy(section_text: str) -> List[EconomyRule]:
    prompt = f"""Extract ALL economy rules, prices, rates, and progression values.
Return JSON: {{"rules": [{{"name": str, "value": any, "unit": str, "notes": str}}]}}

Section:
{section_text[:4000]}"""
    raw = await _call_llm(_EXTRACT_SYSTEM, prompt)
    data = _extract_json(raw)
    rules = []
    for r in data.get("rules", []):
        rules.append(EconomyRule(
            name=r.get("name", ""),
            value=r.get("value"),
            unit=r.get("unit", ""),
            notes=r.get("notes", ""),
        ))
    return rules


async def _extract_units(section_text: str, genre: str) -> List[dict]:
    prompt = f"""Extract ALL unit/ship/character classes with their stats.
Genre: {genre}
Return JSON: {{"units": [{{"name": str, "role": str, "stats": {{}}, "special_traits": [], "variants": []}}]}}

Section:
{section_text[:6000]}"""
    raw = await _call_llm(_EXTRACT_SYSTEM, prompt, max_tokens=6000)
    data = _extract_json(raw)
    return data.get("units", [])


async def _extract_services(section_text: str, genre: str) -> List[ServerService]:
    prompt = f"""Extract the server architecture — list every backend service needed.
Genre: {genre}
Return JSON: {{"services": [{{"name": str, "responsibilities": [], "db_type": str, "port": int, "dependencies": []}}]}}

Section:
{section_text[:4000]}"""
    raw = await _call_llm(_EXTRACT_SYSTEM, prompt)
    data = _extract_json(raw)
    services = []
    for s in data.get("services", []):
        services.append(ServerService(
            name=s.get("name", ""),
            responsibilities=s.get("responsibilities", []),
            db_type=s.get("db_type", "postgresql"),
            framework="fastapi",
            port=s.get("port", 8000),
            dependencies=s.get("dependencies", []),
        ))
    return services


async def _extract_ui_screens(section_text: str) -> List[UIScreen]:
    prompt = f"""Extract ALL UI screens/pages the game needs.
Return JSON: {{"screens": [{{"name": str, "route": str, "components": [], "websocket_events": [], "store_slices": []}}]}}

Section:
{section_text[:4000]}"""
    raw = await _call_llm(_EXTRACT_SYSTEM, prompt)
    data = _extract_json(raw)
    screens = []
    for s in data.get("screens", []):
        screens.append(UIScreen(
            name=s.get("name", ""),
            route=s.get("route", ""),
            components=s.get("components", []),
            websocket_events=s.get("websocket_events", []),
            store_slices=s.get("store_slices", []),
        ))
    return screens


async def _extract_meta(full_text: str) -> dict:
    prompt = f"""Extract top-level game metadata from this GDD.
Return JSON: {{
  "title": str,
  "genre": str,
  "description": str (2-3 sentences),
  "max_players": int,
  "tick_rate_ms": int,
  "uses_websocket": bool,
  "faction_caps": {{}},
  "world_rules": {{}}
}}

GDD (first 3000 chars):
{full_text[:3000]}"""
    raw = await _call_llm(_EXTRACT_SYSTEM, prompt)
    return _extract_json(raw)


# ── Public API ────────────────────────────────────────────────────────────────

async def parse_gdd(text: str, filename: str = "gdd.txt") -> GDDBuildSpec:
    """
    Parse a full GDD text into a GDDBuildSpec.
    Runs LLM extraction per section in sequence.
    """
    sections = split_sections(text)
    meta = await _extract_meta(text)

    title = meta.get("title", filename.replace(".txt", "").replace(".md", ""))
    genre = meta.get("genre", "unknown")
    description = meta.get("description", "")

    genre_profile = profile_from_gdd(text)
    if genre_profile.genre == "unknown" and genre != "unknown":
        genre_profile.genre = genre  # type: ignore

    # Find best sections for each extraction domain
    combat_text = _best_section(sections, ["combat", "battle", "fight", "weapon", "damage", "hit_chance"])
    economy_text = _best_section(sections, ["economy", "market", "currency", "price", "resource", "mining"])
    units_text   = _best_section(sections, ["ship", "unit", "class", "character", "hero", "vehicle"])
    arch_text    = _best_section(sections, ["architecture", "server", "service", "backend", "system"])
    ui_text      = _best_section(sections, ["ui", "interface", "screen", "hud", "frontend", "view"])

    combat_formulas = await _extract_combat(combat_text) if combat_text else []
    economy_rules   = await _extract_economy(economy_text) if economy_text else []
    unit_list       = await _extract_units(units_text or text[:8000], genre) if units_text or text else []
    services        = await _extract_services(arch_text or text[:4000], genre)
    ui_screens      = await _extract_ui_screens(ui_text or text[:4000])

    # Build ShipClass objects if space_mmo
    ship_classes = []
    if genre_profile.genre == "space_mmo":
        for u in unit_list:
            stats = u.get("stats", {})
            ship_classes.append(ShipClass(
                name=u.get("name", ""),
                role=u.get("role", ""),
                hp=int(stats.get("hp", stats.get("hull", 0))),
                shield=int(stats.get("shield", 0)),
                armor=int(stats.get("armor", 0)),
                speed=float(stats.get("speed", stats.get("velocity", 0.0))),
                cargo=int(stats.get("cargo", 0)),
                crew=int(stats.get("crew", 0)),
                weapon_slots=int(stats.get("weapon_slots", 0)),
                module_slots=int(stats.get("module_slots", 0)),
                special_traits=u.get("special_traits", []),
                variants=u.get("variants", []),
            ))

    # Use genre_profile services if LLM returned none
    if not services and genre_profile.backend_services:
        port = 8001
        for svc_name in genre_profile.backend_services:
            services.append(ServerService(
                name=svc_name,
                responsibilities=[],
                db_type="postgresql",
                port=port,
            ))
            port += 1

    # Use genre_profile screens if LLM returned none
    if not ui_screens and genre_profile.ui_screens:
        for screen_name in genre_profile.ui_screens:
            ui_screens.append(UIScreen(
                name=screen_name,
                route=f"/{screen_name.replace('_', '-')}",
            ))

    return GDDBuildSpec(
        title=title,
        genre=genre,
        description=description,
        genre_profile=genre_profile,
        ship_classes=ship_classes,
        unit_classes=unit_list if genre_profile.genre != "space_mmo" else [],
        combat_formulas=combat_formulas,
        economy_rules=economy_rules,
        server_services=services,
        ui_screens=ui_screens,
        faction_caps=meta.get("faction_caps", {}),
        world_rules=meta.get("world_rules", {}),
        max_players=int(meta.get("max_players", 1000)),
        tick_rate_ms=int(meta.get("tick_rate_ms", 100)),
        uses_websocket=bool(meta.get("uses_websocket", True)),
        raw_sections=sections,
    )


def _best_section(sections: Dict[str, str], keywords: List[str]) -> str:
    """Return concatenated content of sections whose keys match any keyword."""
    matched = []
    for key, content in sections.items():
        if any(kw in key for kw in keywords):
            matched.append(content)
    return "\n".join(matched)


def parse_gdd_sync(text: str, filename: str = "gdd.txt") -> GDDBuildSpec:
    """
    Synchronous wrapper for parse_gdd.
    Use this instead of incorrectly attempting to run the async parse_gdd function in a thread pool.
    """
    import asyncio
    try:
        # Check if there's already a running event loop
        loop = asyncio.get_running_loop()
        # If we're in an async context, we need to run in a thread
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(asyncio.run, parse_gdd(text, filename))
            return future.result()
    except RuntimeError:
        # No running event loop, safe to use asyncio.run
        return asyncio.run(parse_gdd(text, filename))
