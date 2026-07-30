"""
core/live_ops_planner.py
=========================
12-week live ops content calendar generator — Prosper v5.4.

Works for any platform. For Roblox, generates Luau event framework files.
For Godot, generates GDScript event manager. For others, JavaScript/Python.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from core.llm import llm_call


@dataclass
class LiveOpsEvent:
    week: int
    name: str
    event_type: str          # seasonal | challenge | limited_time_pass | double_rewards | community
    description: str
    reward_description: str
    duration_days: int
    code_hooks: List[str] = field(default_factory=list)


@dataclass
class LiveOpsPlan:
    game_title: str
    platform: str
    genre: str
    weeks: int
    events: List[LiveOpsEvent]
    event_framework_files: Dict[str, str]
    calendar_markdown: str


async def generate_live_ops_plan(game_spec: dict, weeks: int = 12) -> LiveOpsPlan:
    title    = game_spec.get("title", "Game")
    platform = game_spec.get("platform", "roblox+lua")
    genre    = game_spec.get("genre", "adventure")
    desc     = game_spec.get("description", title)

    prompt = f"""You are a live ops designer for the game "{title}" (genre: {genre}, platform: {platform}).

Generate a {weeks}-week live ops content calendar as a JSON array. Each entry:
{{
  "week": 1,
  "name": "Launch Celebration",
  "event_type": "seasonal",
  "description": "...",
  "reward_description": "...",
  "duration_days": 7,
  "code_hooks": ["EventManager:StartEvent('launch')", "..."]
}}

Event type rotation:
- Week 1: launch event (seasonal)
- Weeks 2-4: weekly challenges (challenge)
- Week 5: first seasonal event (seasonal)
- Weeks 6-7: limited-time pass (limited_time_pass)
- Week 8: double rewards weekend (double_rewards)
- Weeks 9-10: community event (community)
- Weeks 11-12: anniversary / milestone (seasonal)
- Repeat / escalate for additional weeks

Make all event names and descriptions specific to the game's genre and theme.
Return ONLY valid JSON array. No markdown."""

    try:
        raw = await llm_call(prompt, system="You are a game live ops expert. Return only valid JSON.", mode="json")
        events_raw = json.loads(raw) if isinstance(raw, str) else raw
    except Exception:
        events_raw = _default_events(weeks, genre)

    events = []
    for e in events_raw[:weeks]:
        events.append(LiveOpsEvent(
            week=e.get("week", 1),
            name=e.get("name", f"Week {e.get('week', 1)} Event"),
            event_type=e.get("event_type", "challenge"),
            description=e.get("description", ""),
            reward_description=e.get("reward_description", "Exclusive badge"),
            duration_days=e.get("duration_days", 7),
            code_hooks=e.get("code_hooks", []),
        ))

    framework = _generate_event_framework(platform, events)
    calendar  = _build_calendar_markdown(title, events)

    return LiveOpsPlan(
        game_title=title,
        platform=platform,
        genre=genre,
        weeks=weeks,
        events=events,
        event_framework_files=framework,
        calendar_markdown=calendar,
    )


def _default_events(weeks: int, genre: str) -> list:
    templates = [
        {"week": 1, "event_type": "seasonal",         "name": "Launch Celebration",     "duration_days": 7},
        {"week": 2, "event_type": "challenge",         "name": "Speed Run Challenge",    "duration_days": 7},
        {"week": 3, "event_type": "challenge",         "name": "Score Attack Week",      "duration_days": 7},
        {"week": 4, "event_type": "challenge",         "name": "Community Goals",        "duration_days": 7},
        {"week": 5, "event_type": "seasonal",          "name": "Summer Festival",        "duration_days": 10},
        {"week": 6, "event_type": "limited_time_pass", "name": "Explorer Pass",          "duration_days": 14},
        {"week": 7, "event_type": "challenge",         "name": "Hardcore Week",          "duration_days": 7},
        {"week": 8, "event_type": "double_rewards",    "name": "Double XP Weekend",      "duration_days": 3},
        {"week": 9, "event_type": "community",         "name": "Fan Art Contest",        "duration_days": 7},
        {"week":10, "event_type": "challenge",         "name": "Leaderboard Sprint",     "duration_days": 7},
        {"week":11, "event_type": "seasonal",          "name": "Halloween Horrors",      "duration_days": 14},
        {"week":12, "event_type": "seasonal",          "name": "Anniversary Celebration","duration_days": 7},
    ]
    result = []
    for t in templates[:weeks]:
        result.append({**t, "description": f"{t['name']} event for {genre} game",
                       "reward_description": "Exclusive badge + in-game currency",
                       "code_hooks": [f"EventManager:StartEvent('{t['name'].lower().replace(' ', '_')}')"]})
    return result


def _generate_event_framework(platform: str, events: List[LiveOpsEvent]) -> Dict[str, str]:
    if platform == "roblox+lua":
        return generate_roblox_event_framework()
    elif platform == "godot+gdscript":
        return _generate_godot_event_framework()
    elif platform in ("phaser+js", "pygame"):
        return _generate_js_event_framework()
    return generate_roblox_event_framework()


def generate_roblox_event_framework() -> Dict[str, str]:
    """Hardcoded (not LLM) Luau event framework files."""
    return {
        "ServerScriptService/EventManager.server.lua": """-- EventManager.server.lua
-- Generated by Prosper v5.4 — Live Ops Framework

local DSService  = game:GetService("DataStoreService")
local Players    = game:GetService("Players")

local EventStore = DSService:GetDataStore("LiveOpsEvents")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local _activeEvents = {}
local _eventData    = {}

local EventManager = {}

-- Load persisted event state
local function loadEvents()
    local ok, data = pcall(EventStore.GetAsync, EventStore, "ActiveEvents")
    _eventData = (ok and data) or {}
end

function EventManager:StartEvent(eventId, durationDays)
    local expires = os.time() + (durationDays or 7) * 86400
    _activeEvents[eventId] = {started = os.time(), expires = expires}
    _eventData[eventId] = _activeEvents[eventId]
    pcall(EventStore.SetAsync, EventStore, "ActiveEvents", _eventData)
    print("[EventManager] Started:", eventId, "expires:", expires)
    -- Notify all clients
    for _, player in ipairs(Players:GetPlayers()) do
        -- Fire a RemoteEvent to update client UI
    end
end

function EventManager:EndEvent(eventId)
    _activeEvents[eventId] = nil
    _eventData[eventId] = nil
    pcall(EventStore.SetAsync, EventStore, "ActiveEvents", _eventData)
end

function EventManager:IsActive(eventId)
    local e = _activeEvents[eventId]
    if not e then return false end
    if os.time() > e.expires then
        self:EndEvent(eventId)
        return false
    end
    return true
end

function EventManager:GetActiveEvents()
    local active = {}
    for id, data in pairs(_activeEvents) do
        if os.time() <= data.expires then
            table.insert(active, {id=id, expires=data.expires})
        end
    end
    return active
end

-- Auto-expire check every 60 seconds
task.spawn(function()
    while true do
        task.wait(60)
        for id, data in pairs(_activeEvents) do
            if os.time() > data.expires then
                EventManager:EndEvent(id)
                print("[EventManager] Auto-expired:", id)
            end
        end
    end
end)

loadEvents()
return EventManager
""",
        "ServerScriptService/LimitedTimePass.server.lua": """-- LimitedTimePass.server.lua
-- Generated by Prosper v5.4 — Limited Time Gamepass System

local MarketplaceService = game:GetService("MarketplaceService")
local DSService          = game:GetService("DataStoreService")
local Players            = game:GetService("Players")

local PassStore = DSService:GetDataStore("LimitedTimePasses")

-- Configuration: {passId = {expires = unix_timestamp, name = "..."}, ...}
local LIMITED_PASSES = {
    -- Populate from Live Ops calendar
    -- [123456] = {name = "Explorer Pass", expires = 1720000000, price = 100}
}

local LimitedTimePass = {}

function LimitedTimePass:IsAvailable(passId)
    local cfg = LIMITED_PASSES[passId]
    if not cfg then return false end
    return os.time() < cfg.expires
end

function LimitedTimePass:PromptPurchase(player, passId)
    if not self:IsAvailable(passId) then
        warn("[LimitedTimePass] Pass expired:", passId)
        return
    end
    MarketplaceService:PromptGamePassPurchase(player, passId)
end

function LimitedTimePass:PlayerOwns(player, passId)
    local ok, owns = pcall(
        MarketplaceService.UserOwnsGamePassAsync, MarketplaceService,
        player.UserId, passId)
    return ok and owns
end

function LimitedTimePass:RegisterPass(passId, name, expiresUnix, price)
    LIMITED_PASSES[passId] = {name=name, expires=expiresUnix, price=price}
end

return LimitedTimePass
""",
        "ServerScriptService/WeeklyChallenge.server.lua": """-- WeeklyChallenge.server.lua
-- Generated by Prosper v5.4 — Weekly Challenge System

local DSService = game:GetService("DataStoreService")
local Players   = game:GetService("Players")

local ChallengeStore = DSService:GetDataStore("WeeklyChallenges")

-- Active challenges configuration
local CURRENT_CHALLENGES = {
    -- {id="kill_100", name="100 Kills", goal=100, stat="kills", reward={currency=500}}
}

local _playerProgress = {}

local WeeklyChallenge = {}

function WeeklyChallenge:LoadProgress(player)
    local ok, data = pcall(ChallengeStore.GetAsync, ChallengeStore, tostring(player.UserId))
    _playerProgress[player.UserId] = (ok and data) or {}
end

function WeeklyChallenge:SaveProgress(player)
    local data = _playerProgress[player.UserId]
    if data then
        pcall(ChallengeStore.SetAsync, ChallengeStore, tostring(player.UserId), data)
    end
end

function WeeklyChallenge:UpdateProgress(player, stat, amount)
    local uid = player.UserId
    _playerProgress[uid] = _playerProgress[uid] or {}
    for _, challenge in ipairs(CURRENT_CHALLENGES) do
        if challenge.stat == stat then
            local prev = _playerProgress[uid][challenge.id] or 0
            local newVal = prev + amount
            _playerProgress[uid][challenge.id] = newVal
            if prev < challenge.goal and newVal >= challenge.goal then
                WeeklyChallenge:GrantReward(player, challenge)
            end
        end
    end
end

function WeeklyChallenge:GrantReward(player, challenge)
    print("[WeeklyChallenge] Completed:", challenge.name, "by", player.Name)
    -- Hook into DataManager to grant reward
    local dm = require(game.ServerScriptService:FindFirstChild("DataManager"))
    if dm and challenge.reward then
        if challenge.reward.currency then
            dm:IncrementData(player, "currency", challenge.reward.currency)
        end
    end
end

function WeeklyChallenge:SetChallenges(challenges)
    CURRENT_CHALLENGES = challenges
end

Players.PlayerAdded:Connect(function(p) task.spawn(WeeklyChallenge.LoadProgress, WeeklyChallenge, p) end)
Players.PlayerRemoving:Connect(function(p) WeeklyChallenge:SaveProgress(p) end)

return WeeklyChallenge
""",
    }


def _generate_godot_event_framework() -> Dict[str, str]:
    return {
        "scripts/EventManager.gd": """# EventManager.gd — Autoload
# Generated by Prosper v5.4 — Live Ops Framework

extends Node

var _active_events: Dictionary = {}

func start_event(event_id: String, duration_days: int = 7) -> void:
\tvar expires = Time.get_unix_time_from_system() + duration_days * 86400
\t_active_events[event_id] = {"started": Time.get_unix_time_from_system(), "expires": expires}
\tprint("[EventManager] Started: ", event_id)

func is_active(event_id: String) -> bool:
\tvar e = _active_events.get(event_id)
\tif not e: return false
\tif Time.get_unix_time_from_system() > e.expires:
\t\t_active_events.erase(event_id)
\t\treturn false
\treturn true

func get_active_events() -> Array:
\treturn _active_events.keys().filter(func(k): return is_active(k))
""",
    }


def _generate_js_event_framework() -> Dict[str, str]:
    return {
        "server/eventManager.js": """// eventManager.js — Prosper v5.4 Live Ops Framework
const _activeEvents = {};
const EventManager = {
  start(id, durationDays = 7) {
    _activeEvents[id] = { started: Date.now(), expires: Date.now() + durationDays * 86400000 };
    console.log('[EventManager] Started:', id);
  },
  isActive(id) {
    const e = _activeEvents[id];
    if (!e) return false;
    if (Date.now() > e.expires) { delete _activeEvents[id]; return false; }
    return true;
  },
  getActive() { return Object.keys(_activeEvents).filter(k => this.isActive(k)); },
};
module.exports = EventManager;
""",
    }


def _build_calendar_markdown(title: str, events: List[LiveOpsEvent]) -> str:
    lines = [
        f"# {title} — 12-Week Live Ops Calendar",
        "",
        "| Week | Event | Type | Duration | Reward |",
        "|------|-------|------|----------|--------|",
    ]
    for e in events:
        lines.append(
            f"| {e.week} | {e.name} | {e.event_type} | {e.duration_days}d | {e.reward_description} |"
        )
    lines += [
        "",
        "## Event Rotation Strategy",
        "- **Weeks 1-4**: Launch momentum — launch event + weekly challenges",
        "- **Weeks 5-8**: Revenue push — seasonal event + limited-time pass + double rewards",
        "- **Weeks 9-12**: Community & retention — community event + milestone celebration",
        "",
        "## Code Integration",
        "```lua",
        "-- Start an event",
        "local EventManager = require(ServerScriptService.EventManager)",
        'EventManager:StartEvent("launch_celebration", 7)',
        "",
        "-- Check in gameplay code",
        'if EventManager:IsActive("double_rewards") then',
        "    reward = reward * 2",
        "end",
        "```",
    ]
    return "\n".join(lines)
