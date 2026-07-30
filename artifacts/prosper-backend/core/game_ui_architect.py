"""
core/game_ui_architect.py
==========================
Generates a complete UI architecture plan BEFORE any component code is written.
Produces: Zustand store shape, WebSocket event catalogue, screen/route map,
component tree, and typed API hooks — all grounded in the GDDBuildSpec.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import httpx

from core.gdd_parser import GDDBuildSpec, UIScreen


# ── Data models ───────────────────────────────────────────────────────────────

@dataclass
class StoreSlice:
    name: str
    state_shape: Dict[str, str]          # field -> typescript type
    actions: List[str]
    websocket_bindings: List[str]        # WS event names that update this slice


@dataclass
class WSEvent:
    event_type: str
    direction: str                       # "client→server" | "server→client" | "both"
    payload_shape: Dict[str, str]
    updates_store_slices: List[str]
    description: str = ""


@dataclass
class ComponentNode:
    name: str
    screen: str
    store_slices: List[str]
    ws_events: List[str]
    children: List[str] = field(default_factory=list)
    props: Dict[str, str] = field(default_factory=dict)


@dataclass
class UIArchitecturePlan:
    game_title: str
    genre: str
    store_slices: List[StoreSlice] = field(default_factory=list)
    ws_events: List[WSEvent] = field(default_factory=list)
    screens: List[UIScreen] = field(default_factory=list)
    component_tree: List[ComponentNode] = field(default_factory=list)
    router_config: str = ""             # React Router config code
    zustand_store_code: str = ""        # Generated store.ts
    ws_client_code: str = ""            # Generated wsClient.ts
    types_code: str = ""                # Generated types.ts

    def to_dict(self) -> dict:
        return {
            "game_title": self.game_title,
            "genre": self.genre,
            "store_slices": [
                {"name": s.name, "state": s.state_shape, "actions": s.actions,
                 "ws_bindings": s.websocket_bindings}
                for s in self.store_slices
            ],
            "ws_events": [
                {"type": e.event_type, "direction": e.direction,
                 "payload": e.payload_shape, "updates": e.updates_store_slices}
                for e in self.ws_events
            ],
            "screens": [vars(s) for s in self.screens],
            "component_tree": [vars(c) for c in self.component_tree],
        }


# ── LLM helpers ───────────────────────────────────────────────────────────────

def _llm(prompt: str, max_tokens: int = 6000) -> str:
    url = os.getenv("PUTER_BASE", "http://localhost:3099/v1") + "/chat/completions"
    secret = os.getenv("PROSPER_SECRET_KEY", "")
    payload = {
        "model": "gpt-5.4-nano",
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content":
             "You are a senior frontend architect. Return only valid code or JSON. No markdown fences."},
            {"role": "user", "content": prompt},
        ],
    }
    try:
        r = httpx.post(url, json=payload,
                       headers={"X-Prosper-Secret": secret} if secret else {},
                       timeout=120)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except Exception as e:
        return f"// LLM error: {e}\n"


def _extract_json(text: str) -> dict:
    text = text.strip()
    s, e = text.find("{"), text.rfind("}") + 1
    if s == -1:
        return {}
    try:
        return json.loads(text[s:e])
    except Exception:
        return {}


# ── Store generator ───────────────────────────────────────────────────────────

def _plan_store_slices(spec: GDDBuildSpec) -> List[StoreSlice]:
    screens = [s.name for s in spec.ui_screens] if spec.ui_screens else []
    units = [s.name for s in spec.ship_classes] if spec.ship_classes else []

    prompt = f"""Design Zustand store slices for a {spec.genre} game called '{spec.title}'.

Screens: {', '.join(screens) or 'main, game, hud, inventory'}
Unit types: {', '.join(units) or 'player units'}
Has economy: {bool(spec.economy_rules)}
Has factions: {bool(spec.faction_caps)}
WebSocket: {spec.uses_websocket}

Return JSON:
{{
  "slices": [
    {{
      "name": "playerSlice",
      "state_shape": {{"playerId": "string", "position": "Vec3", "hp": "number"}},
      "actions": ["setPosition", "takeDamage", "respawn"],
      "websocket_bindings": ["player_move", "player_damaged"]
    }}
  ]
}}"""
    data = _extract_json(_llm(prompt))
    slices = []
    for s in data.get("slices", []):
        slices.append(StoreSlice(
            name=s.get("name", ""),
            state_shape=s.get("state_shape", {}),
            actions=s.get("actions", []),
            websocket_bindings=s.get("websocket_bindings", []),
        ))
    if not slices:
        slices = _default_slices(spec)
    return slices


def _default_slices(spec: GDDBuildSpec) -> List[StoreSlice]:
    base = [
        StoreSlice("playerSlice",
                   {"playerId": "string", "username": "string", "hp": "number", "position": "Vec3"},
                   ["setPlayer", "updateHP", "setPosition"],
                   ["player_join", "player_move", "player_damaged"]),
        StoreSlice("uiSlice",
                   {"activeScreen": "string", "modalOpen": "boolean", "notifications": "Notification[]"},
                   ["setScreen", "openModal", "closeModal", "addNotification"],
                   []),
        StoreSlice("chatSlice",
                   {"messages": "ChatMessage[]", "channel": "string"},
                   ["addMessage", "setChannel"],
                   ["chat_message"]),
    ]
    if spec.economy_rules:
        base.append(StoreSlice("economySlice",
                               {"balance": "number", "inventory": "Item[]", "marketOrders": "Order[]"},
                               ["setBalance", "addItem", "removeItem", "setOrders"],
                               ["balance_update", "market_update"]))
    if spec.faction_caps:
        base.append(StoreSlice("factionSlice",
                               {"factionId": "string", "rank": "string", "members": "number"},
                               ["setFaction", "updateRank"],
                               ["faction_update"]))
    return base


def _plan_ws_events(spec: GDDBuildSpec, slices: List[StoreSlice]) -> List[WSEvent]:
    all_bindings = set()
    for s in slices:
        all_bindings.update(s.websocket_bindings)

    prompt = f"""Define all WebSocket events for a {spec.genre} game called '{spec.title}'.

Known event names from store bindings: {', '.join(all_bindings)}

For each event return the direction (client→server | server→client | both) and payload shape.
Return JSON:
{{
  "events": [
    {{
      "event_type": "player_move",
      "direction": "client→server",
      "payload_shape": {{"x": "number", "y": "number", "z": "number"}},
      "updates_store_slices": ["playerSlice"],
      "description": "Player position update"
    }}
  ]
}}"""
    data = _extract_json(_llm(prompt))
    events = []
    for e in data.get("events", []):
        events.append(WSEvent(
            event_type=e.get("event_type", ""),
            direction=e.get("direction", "both"),
            payload_shape=e.get("payload_shape", {}),
            updates_store_slices=e.get("updates_store_slices", []),
            description=e.get("description", ""),
        ))

    # Ensure mandatory events exist
    existing = {ev.event_type for ev in events}
    for mandatory in ["player_join", "player_leave", "chat_message", "state_sync", "error"]:
        if mandatory not in existing:
            events.append(WSEvent(mandatory, "both", {"type": "string"}, [], ""))
    return events


# ── Code generators ───────────────────────────────────────────────────────────

def _gen_zustand_store(slices: List[StoreSlice], title: str) -> str:
    prompt = f"""Generate a complete Zustand store (store.ts) for '{title}'.

Slices and their state:
{json.dumps([{"name": s.name, "state": s.state_shape, "actions": s.actions} for s in slices], indent=2)}

Requirements:
- TypeScript, Zustand v4 with immer middleware
- One create() call per slice combined with combine() or separate createSlice pattern
- Full TypeScript types for all state and actions
- Export useStore hook and individual slice selectors
- Include devtools middleware in development"""
    return _llm(prompt, max_tokens=5000)


def _gen_ws_client(events: List[WSEvent], title: str, tick_ms: int) -> str:
    client_events = [e for e in events if "client→server" in e.direction or e.direction == "both"]
    server_events = [e for e in events if "server→client" in e.direction or e.direction == "both"]

    prompt = f"""Generate a WebSocket client module (wsClient.ts) for '{title}'.

Client→Server events (what we send):
{json.dumps([{"type": e.event_type, "payload": e.payload_shape} for e in client_events[:10]], indent=2)}

Server→Client events (what we receive):
{json.dumps([{"type": e.event_type, "updates": e.updates_store_slices} for e in server_events[:10]], indent=2)}

Requirements:
- TypeScript class WSClient
- Auto-reconnect with exponential backoff (max 5 attempts)
- Message queue that flushes on reconnect
- Typed send<T>(eventType, payload: T) method
- subscribe(eventType, handler) / unsubscribe() pattern
- Heartbeat ping every {max(tick_ms * 10, 5000)}ms
- Import and update Zustand store slices on receive
- Export singleton wsClient instance"""
    return _llm(prompt, max_tokens=5000)


def _gen_types(spec: GDDBuildSpec, slices: List[StoreSlice], events: List[WSEvent]) -> str:
    unit_types = ""
    if spec.ship_classes:
        unit_types = "\n".join(
            f"  | '{s.name}'" for s in spec.ship_classes
        )
    prompt = f"""Generate a TypeScript types file (types.ts) for '{spec.title}'.

Game genre: {spec.genre}

Unit/Ship types:
{unit_types or "  | 'Player'"}

Store slice state shapes:
{json.dumps([{"slice": s.name, "shape": s.state_shape} for s in slices], indent=2)}

WebSocket event payload shapes:
{json.dumps([{"event": e.event_type, "payload": e.payload_shape} for e in events[:15]], indent=2)}

Generate: all interfaces, type aliases, union types, and enums needed.
Include Vec2, Vec3, UUID type aliases. Export everything."""
    return _llm(prompt, max_tokens=4000)


def _gen_router(screens: List[UIScreen], title: str) -> str:
    routes_json = json.dumps(
        [{"name": s.name, "route": s.route or f"/{s.name.replace('_', '-')}"}
         for s in screens],
        indent=2
    )
    prompt = f"""Generate React Router v6 configuration (router.tsx) for '{title}'.

Screens and routes:
{routes_json}

Requirements:
- createBrowserRouter with nested layouts
- Lazy loading for all screen components (React.lazy + Suspense)
- ProtectedRoute wrapper that checks auth state from Zustand
- 404 fallback route
- Export RouterProvider component"""
    return _llm(prompt, max_tokens=3000)


def _gen_component_tree(screens: List[UIScreen], slices: List[StoreSlice]) -> List[ComponentNode]:
    nodes = []
    slice_names = [s.name for s in slices]
    for screen in screens:
        relevant_slices = screen.store_slices or slice_names[:2]
        nodes.append(ComponentNode(
            name=f"{screen.name.title().replace('_', '')}Screen",
            screen=screen.name,
            store_slices=relevant_slices,
            ws_events=screen.websocket_events,
            children=screen.components,
        ))
    return nodes


# ── Public API ────────────────────────────────────────────────────────────────

def plan_ui_architecture(spec: GDDBuildSpec) -> UIArchitecturePlan:
    """
    Generate a full UI architecture plan from a GDDBuildSpec.
    Call this BEFORE generating any component code.
    """
    screens = spec.ui_screens
    if not screens and spec.genre_profile:
        from core.gdd_parser import UIScreen as US
        screens = [US(name=n, route=f"/{n.replace('_', '-')}")
                   for n in spec.genre_profile.ui_screens]

    # Step 1: Plan store slices
    slices = _plan_store_slices(spec)

    # Step 2: Plan WS events (depends on slices for binding names)
    events = _plan_ws_events(spec, slices)

    # Step 3: Generate code artifacts
    store_code  = _gen_zustand_store(slices, spec.title)
    ws_code     = _gen_ws_client(events, spec.title, spec.tick_rate_ms)
    types_code  = _gen_types(spec, slices, events)
    router_code = _gen_router(screens, spec.title)

    # Step 4: Build component tree
    component_tree = _gen_component_tree(screens, slices)

    return UIArchitecturePlan(
        game_title=spec.title,
        genre=spec.genre,
        store_slices=slices,
        ws_events=events,
        screens=screens,
        component_tree=component_tree,
        router_config=router_code,
        zustand_store_code=store_code,
        ws_client_code=ws_code,
        types_code=types_code,
    )
