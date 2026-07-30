"""
core/narrative_generator.py — LLM-Powered Narrative Generator
==============================================================
Prosper v5.5 — Narrative & Dialogue System

Turns a game spec (title, genre, platform, description) into a full QuestGraph
with branching dialogue trees, using Prosper's multi-provider LLM chain.

Public API
----------
    graph = await generate_quest_graph(title, genre, platform, description, n_quests=5)
    files = await generate_narrative_files(game_spec)

generate_narrative_files() returns a {path: content} dict ready to be merged
into any game build:
  - For godot+gdscript  → GDScript .gd resource files + .tres data files
  - For roblox+lua      → Luau module scripts
  - For phaser+js       → JSON data + JS manager class
  - For all             → narrative_data.json
"""
from __future__ import annotations

import json
import logging
import re
import uuid
from typing import Any

from core.llm import llm_call
from core.narrative_quest_graph import (
    Objective, Reward, PlayerChoice, DialogueLine,
    DialogueTree, QuestNode, QuestGraph,
)

logger = logging.getLogger("prosper.narrative_generator")

# Genres that always get a narrative system
NARRATIVE_GENRES = frozenset({
    "rpg", "adventure", "horror", "survival", "stealth",
    "platformer", "sandbox", "simulator",
})

# Genre → recommended quest count
_QUEST_COUNT: dict[str, int] = {
    "rpg":        8,
    "adventure":  6,
    "horror":     5,
    "survival":   4,
    "stealth":    5,
    "platformer": 3,
    "sandbox":    4,
    "simulator":  3,
}


def _quest_count_for_genre(genre: str) -> int:
    return _QUEST_COUNT.get(genre, 4)


def _strip_fences(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("```"):
        lines = raw.splitlines()
        end = -1 if lines[-1].strip() == "```" else len(lines)
        raw = "\n".join(lines[1:end])
    return raw.strip()


def _parse_json_from_llm(raw: str, fallback: Any = None) -> Any:
    raw = _strip_fences(raw)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Try to extract first {...} or [...]
        for pattern in (r'\{.*\}', r'\[.*\]'):
            m = re.search(pattern, raw, re.DOTALL)
            if m:
                try:
                    return json.loads(m.group())
                except json.JSONDecodeError:
                    pass
    logger.warning("[Narrative] JSON parse failed, using fallback")
    return fallback


# ── Quest Graph Generation ─────────────────────────────────────────────────────

_QUEST_GRAPH_SYSTEM = """You are a professional narrative designer for video games.
You create immersive, genre-appropriate quest chains with branching dialogue.
Always return valid JSON. Never use markdown fences inside JSON strings."""


async def generate_quest_graph(
    title: str,
    genre: str,
    platform: str,
    description: str,
    n_quests: int | None = None,
) -> QuestGraph:
    """
    Generate a complete QuestGraph for a game using LLM.
    Returns a fully-populated QuestGraph object.
    """
    n = n_quests or _quest_count_for_genre(genre)

    prompt = f"""Design a complete quest graph for this game:

Title: {title}
Genre: {genre}
Platform: {platform}
Description: {description}

Requirements:
- Create exactly {n} quests total. At least 2 must be main quests (is_main_quest: true).
- Each quest must have 2–4 objectives with realistic types (kill/collect/talk/reach/deliver/craft/escort/survive/protect/activate).
- Each quest must have 1 dialogue tree for the quest giver (context: "quest_start") and 1 for completion (context: "quest_complete").
- Each dialogue tree must have at least 4 lines. Include 1–2 player choice branches.
- Rewards must be genre-appropriate (RPG: XP+gold+items, Horror: items only, Survival: crafting items).
- Prerequisites and next_quests must form a valid DAG (no circular dependencies).
- NPC names must be thematic and fit the {genre} genre.
- World flags must list every global boolean the quest system tracks (e.g. "met_elder", "village_saved").
- The starting_quest_id must be the id of the first quest the player receives.

Return ONLY a valid JSON object in this exact schema:
{{
  "title": "{title}",
  "genre": "{genre}",
  "platform": "{platform}",
  "starting_quest_id": "q_001",
  "global_npcs": ["NPC1", "NPC2"],
  "world_flags": ["flag_name_1", "flag_name_2"],
  "quests": [
    {{
      "id": "q_001",
      "title": "Quest Title",
      "description": "Full description shown in quest log.",
      "giver_npc": "NPCName",
      "is_main_quest": true,
      "prerequisites": [],
      "next_quests": ["q_002"],
      "genre_tags": ["{genre}"],
      "branch_conditions": [],
      "objectives": [
        {{
          "id": "obj_001",
          "description": "What the player must do",
          "type": "kill",
          "target": "Goblin",
          "count": 5,
          "optional": false,
          "hint": "Goblins roam the forest at night"
        }}
      ],
      "reward": {{
        "xp": 200,
        "gold": 50,
        "items": ["Iron Sword"],
        "reputation": {{"Village": 10}},
        "unlock_quests": []
      }},
      "dialogue_trees": [
        {{
          "id": "dt_q001_start",
          "npc_name": "NPCName",
          "context": "quest_start",
          "first_line_id": "line_001",
          "lines": {{
            "line_001": {{
              "id": "line_001",
              "speaker": "NPCName",
              "text": "Full NPC dialogue line.",
              "emotion": "neutral",
              "auto_advance": false,
              "next_line_id": "",
              "portrait_key": "npc_mayor",
              "sound_key": "",
              "choices": [
                {{
                  "id": "ch_001",
                  "text": "Player response option 1",
                  "next_line_id": "line_002",
                  "condition": "",
                  "effect": ""
                }},
                {{
                  "id": "ch_002",
                  "text": "Player response option 2",
                  "next_line_id": "line_003",
                  "condition": "",
                  "effect": ""
                }}
              ]
            }},
            "line_002": {{
              "id": "line_002",
              "speaker": "NPCName",
              "text": "NPC responds to option 1.",
              "emotion": "happy",
              "auto_advance": true,
              "next_line_id": "",
              "choices": [],
              "portrait_key": "npc_mayor",
              "sound_key": ""
            }}
          }}
        }}
      ]
    }}
  ]
}}"""

    raw = await llm_call(
        prompt,
        system=_QUEST_GRAPH_SYSTEM,
        mode="think",
        max_tokens=8192,
    )

    parsed = _parse_json_from_llm(raw, fallback=None)
    if not parsed or not isinstance(parsed, dict) or "quests" not in parsed:
        logger.error("[Narrative] LLM returned invalid quest graph — using fallback")
        return _fallback_graph(title, genre, platform)

    try:
        graph = QuestGraph.from_dict(parsed)
        logger.info(
            "[Narrative] Generated quest graph: %s — %s",
            title, graph.stats()
        )
        return graph
    except Exception as e:
        logger.error("[Narrative] QuestGraph.from_dict failed: %s", e)
        return _fallback_graph(title, genre, platform)


def _fallback_graph(title: str, genre: str, platform: str) -> QuestGraph:
    """Minimal guaranteed-valid graph when LLM fails."""
    start_line = DialogueLine(
        id="line_start",
        speaker="Elder",
        text=f"Welcome, hero. The land of {title} needs your help.",
        emotion="neutral",
        choices=[
            PlayerChoice(id="ch_yes", text="I will help.", next_line_id="line_accept"),
            PlayerChoice(id="ch_no",  text="Tell me more first.", next_line_id="line_info"),
        ]
    )
    accept_line = DialogueLine(
        id="line_accept", speaker="Elder",
        text="Then go — prove yourself worthy. Return when it is done.",
        emotion="hopeful", auto_advance=True,
    )
    info_line = DialogueLine(
        id="line_info", speaker="Elder",
        text="The darkness has spread from the mountains. Only you can stop it.",
        emotion="sad",
        choices=[PlayerChoice(id="ch_agree", text="I understand. I'll do it.", next_line_id="line_accept")],
    )
    complete_line = DialogueLine(
        id="line_done", speaker="Elder",
        text="You have done it! The village is saved. Take this reward.",
        emotion="happy", auto_advance=True,
    )

    start_tree = DialogueTree(
        id="dt_start_quest", npc_name="Elder", context="quest_start",
        first_line_id="line_start",
        lines={"line_start": start_line, "line_accept": accept_line, "line_info": info_line},
    )
    complete_tree = DialogueTree(
        id="dt_complete_quest", npc_name="Elder", context="quest_complete",
        first_line_id="line_done",
        lines={"line_done": complete_line},
    )

    main_quest = QuestNode(
        id="q_001", title="The Call to Adventure",
        description=f"Speak to the Elder and begin your journey in {title}.",
        giver_npc="Elder", is_main_quest=True,
        objectives=[
            Objective(id="obj_001", description="Speak to the Village Elder",
                      type="talk", target="Elder", count=1),
            Objective(id="obj_002", description="Defeat 5 enemies threatening the village",
                      type="kill", target="Enemy", count=5),
        ],
        reward=Reward(xp=300, gold=100, items=["Health Potion", "Iron Sword"]),
        dialogue_trees=[start_tree, complete_tree],
        genre_tags=[genre],
    )

    return QuestGraph(
        title=title, genre=genre, platform=platform,
        starting_quest_id="q_001",
        quests=[main_quest],
        global_npcs=["Elder"],
        world_flags=["met_elder", "village_saved"],
    )


# ── Per-file generation ────────────────────────────────────────────────────────

async def _generate_ambient_dialogue(npc_name: str, genre: str, world_context: str) -> DialogueTree:
    """Generate ambient (non-quest) dialogue for an NPC."""
    prompt = f"""Create ambient dialogue for an NPC named "{npc_name}" in a {genre} game.
World context: {world_context}

Generate 3 short dialogue lines that the player can trigger by talking to this NPC
when there is no active quest. Include 1 branching choice.

Return ONLY JSON in this schema:
{{
  "id": "dt_{npc_name.lower().replace(' ','_')}_ambient",
  "npc_name": "{npc_name}",
  "context": "ambient",
  "first_line_id": "line_a1",
  "lines": {{
    "line_a1": {{
      "id": "line_a1",
      "speaker": "{npc_name}",
      "text": "...",
      "emotion": "neutral",
      "auto_advance": false,
      "next_line_id": "",
      "choices": [{{"id":"ch_a1","text":"Player line","next_line_id":"line_a2","condition":"","effect":""}}],
      "portrait_key": "",
      "sound_key": ""
    }}
  }}
}}"""
    raw = await llm_call(prompt, system=_QUEST_GRAPH_SYSTEM, mode="code", max_tokens=2048)
    parsed = _parse_json_from_llm(raw, fallback=None)
    if parsed:
        try:
            return DialogueTree.from_dict(parsed)
        except Exception:
            pass
    # Fallback
    line = DialogueLine(
        id="line_a1", speaker=npc_name,
        text=f"I've lived in this world all my life. It's changed since the darkness came.",
        emotion="sad", auto_advance=True,
    )
    return DialogueTree(
        id=f"dt_{npc_name.lower()}_ambient", npc_name=npc_name,
        context="ambient", first_line_id="line_a1",
        lines={"line_a1": line},
    )


# ── Output file generation ─────────────────────────────────────────────────────

async def generate_narrative_files(game_spec: dict[str, Any]) -> dict[str, str]:
    """
    Main entry point. Takes a game_spec dict and returns {path: content}
    ready to be merged into any game build.

    game_spec keys used: title, genre, platform, description
    """
    title       = game_spec.get("title", "Untitled")
    genre       = game_spec.get("genre", "rpg")
    platform    = game_spec.get("platform", "godot+gdscript")
    description = game_spec.get("description", "")

    logger.info("[Narrative] Generating narrative for %s (%s/%s)", title, genre, platform)

    # Generate the quest graph
    graph = await generate_quest_graph(title, genre, platform, description)

    files: dict[str, str] = {}

    # Always include the raw JSON data
    files["narrative/quest_graph.json"] = graph.to_json(indent=2)

    # Platform-specific runtime files
    if "godot" in platform:
        files.update(_godot_narrative_files(graph))
    elif "roblox" in platform:
        files.update(_roblox_narrative_files(graph))
    elif "phaser" in platform or "js" in platform:
        files.update(_phaser_narrative_files(graph))
    elif "pygame" in platform or "python" in platform:
        files.update(_pygame_narrative_files(graph))

    logger.info(
        "[Narrative] Generated %d files for %s. Graph stats: %s",
        len(files), title, graph.stats()
    )
    return files


# ── Godot output ───────────────────────────────────────────────────────────────

def _godot_narrative_files(graph: QuestGraph) -> dict[str, str]:
    """Generate all Godot-specific narrative files from the quest graph."""
    from core.godot_dialogue_templates import (
        DIALOGUE_MANAGER_GD,
        QUEST_MANAGER_GD,
        DIALOGUE_BOX_GD,
        QUEST_LOG_GD,
        NARRATIVE_STATE_GD,
        DIALOGUE_LINE_GD,
        DIALOGUE_BOX_SCENE,
        QUEST_LOG_SCENE,
    )
    files: dict[str, str] = {
        "addons/narrative/DialogueManager.gd":  DIALOGUE_MANAGER_GD,
        "addons/narrative/QuestManager.gd":     QUEST_MANAGER_GD,
        "addons/narrative/DialogueLine.gd":     DIALOGUE_LINE_GD,
        "addons/narrative/NarrativeState.gd":   NARRATIVE_STATE_GD,
        "ui/DialogueBox.gd":                    DIALOGUE_BOX_GD,
        "ui/QuestLog.gd":                       QUEST_LOG_GD,
        "ui/DialogueBox.tscn":                  DIALOGUE_BOX_SCENE,
        "ui/QuestLog.tscn":                     QUEST_LOG_SCENE,
        "narrative/quest_data.tres":            _godot_quest_tres(graph),
        "autoloads.cfg":                        _godot_autoloads_cfg(),
    }
    return files


def _godot_quest_tres(graph: QuestGraph) -> str:
    """Serialize the QuestGraph as a Godot .tres resource string."""
    lines = [
        '[gd_resource type="Resource" script_class="QuestData" format=3]',
        '',
        '[resource]',
        f'title = "{graph.title}"',
        f'genre = "{graph.genre}"',
        f'starting_quest_id = "{graph.starting_quest_id}"',
        f'world_flags = {json.dumps(graph.world_flags)}',
        f'global_npcs = {json.dumps(graph.all_npcs())}',
        '',
        '# Quest data is loaded from narrative/quest_graph.json at runtime',
        '# Use QuestManager.load_from_json("res://narrative/quest_graph.json")',
    ]
    return "\n".join(lines)


def _godot_autoloads_cfg() -> str:
    return """; Prosper v5.5 — Narrative Autoloads
; Add these lines to your project.godot [autoload] section:
;
;   [autoload]
;   QuestManager="*res://addons/narrative/QuestManager.gd"
;   DialogueManager="*res://addons/narrative/DialogueManager.gd"
;   NarrativeState="*res://addons/narrative/NarrativeState.gd"
"""


# ── Roblox output ──────────────────────────────────────────────────────────────

def _roblox_narrative_files(graph: QuestGraph) -> dict[str, str]:
    from core.roblox_narrative_system import (
        QUEST_MANAGER_SERVER,
        QUEST_MANAGER_CLIENT,
        DIALOGUE_MANAGER_SERVER,
        DIALOGUE_CLIENT,
        NARRATIVE_DATA_MODULE,
        NARRATIVE_REMOTES,
    )
    quest_data_lua = _roblox_quest_data_lua(graph)
    files: dict[str, str] = {
        "ServerScriptService/NarrativeServer/QuestManager.server.lua":      QUEST_MANAGER_SERVER,
        "ServerScriptService/NarrativeServer/DialogueManager.server.lua":   DIALOGUE_MANAGER_SERVER,
        "StarterPlayerScripts/NarrativeClient/QuestClient.client.lua":      QUEST_MANAGER_CLIENT,
        "StarterPlayerScripts/NarrativeClient/DialogueClient.client.lua":   DIALOGUE_CLIENT,
        "ReplicatedStorage/NarrativeData/NarrativeData.lua":                NARRATIVE_DATA_MODULE,
        "ReplicatedStorage/NarrativeData/QuestData.lua":                    quest_data_lua,
        "ReplicatedStorage/NarrativeData/Remotes.lua":                      NARRATIVE_REMOTES,
    }
    return files


def _roblox_quest_data_lua(graph: QuestGraph) -> str:
    """Embed the quest graph as a Lua table literal."""
    data_json = graph.to_json(indent=2)
    # Escape for embedding in a Lua string
    escaped = data_json.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f"""-- Auto-generated by Prosper v5.5 Narrative Generator
-- Quest data for: {graph.title}
-- Do not edit manually — regenerate via Prosper

local HttpService = game:GetService("HttpService")

local RAW_JSON = "{escaped}"

local QuestData = HttpService:JSONDecode(RAW_JSON)

return QuestData
"""


# ── Phaser/JS output ───────────────────────────────────────────────────────────

def _phaser_narrative_files(graph: QuestGraph) -> dict[str, str]:
    quest_json = graph.to_json(indent=2)
    manager_js = f"""// Auto-generated by Prosper v5.5 Narrative Generator
// QuestManager.js — Phaser 3 Narrative System for: {graph.title}

import questData from '../narrative/quest_graph.json';

export class QuestManager {{
  constructor(scene) {{
    this.scene = scene;
    this.quests = new Map(questData.quests.map(q => [q.id, q]));
    this.activeQuests = new Map();   // id → {{quest, completedObjectives: Set}}
    this.completedQuests = new Set();
    this.worldFlags = new Set();
    this.startingQuestId = questData.starting_quest_id;
    this.events = scene.events;
  }}

  start() {{
    this.activateQuest(this.startingQuestId);
  }}

  activateQuest(questId) {{
    const quest = this.quests.get(questId);
    if (!quest || this.activeQuests.has(questId) || this.completedQuests.has(questId)) return false;
    // Check prerequisites
    for (const prereq of quest.prerequisites) {{
      if (!this.completedQuests.has(prereq)) return false;
    }}
    this.activeQuests.set(questId, {{
      quest,
      completedObjectives: new Set(),
    }});
    this.events.emit('quest:activated', quest);
    return true;
  }}

  trackObjective(type, target, count = 1) {{
    for (const [questId, state] of this.activeQuests) {{
      for (const obj of state.quest.objectives) {{
        if (obj.type === type && obj.target === target) {{
          const key = obj.id;
          const current = (state.progress?.[key] ?? 0) + count;
          state.progress = state.progress ?? {{}};
          state.progress[key] = current;
          this.events.emit('objective:progress', {{ questId, objectiveId: key, current, required: obj.count }});
          if (current >= obj.count) {{
            state.completedObjectives.add(key);
            this.events.emit('objective:complete', {{ questId, objectiveId: key }});
          }}
        }}
      }}
      this._checkQuestComplete(questId, state);
    }}
  }}

  _checkQuestComplete(questId, state) {{
    const required = state.quest.objectives.filter(o => !o.optional);
    const allDone  = required.every(o => state.completedObjectives.has(o.id));
    if (allDone) this.completeQuest(questId);
  }}

  completeQuest(questId) {{
    const state = this.activeQuests.get(questId);
    if (!state) return;
    this.activeQuests.delete(questId);
    this.completedQuests.add(questId);
    const {{ quest }} = state;
    // Unlock follow-up quests
    for (const nextId of quest.next_quests) {{
      this.activateQuest(nextId);
    }}
    this.events.emit('quest:complete', {{ quest, reward: quest.reward }});
  }}

  getActiveQuests()    {{ return [...this.activeQuests.values()].map(s => s.quest); }}
  getCompletedQuests() {{ return [...this.completedQuests].map(id => this.quests.get(id)); }}
  setFlag(flag)        {{ this.worldFlags.add(flag); this.events.emit('flag:set', flag); }}
  hasFlag(flag)        {{ return this.worldFlags.has(flag); }}

  save() {{
    return {{
      active:    [...this.activeQuests.entries()].map(([id, s]) => ({{
        id, progress: s.progress ?? {{}},
        completedObjectives: [...s.completedObjectives],
      }})),
      completed: [...this.completedQuests],
      flags:     [...this.worldFlags],
    }};
  }}

  load(data) {{
    this.completedQuests = new Set(data.completed ?? []);
    this.worldFlags      = new Set(data.flags ?? []);
    for (const {{ id, progress, completedObjectives }} of (data.active ?? [])) {{
      const quest = this.quests.get(id);
      if (quest) {{
        this.activeQuests.set(id, {{
          quest,
          progress,
          completedObjectives: new Set(completedObjectives),
        }});
      }}
    }}
  }}
}}

export class DialogueManager {{
  constructor(scene, questManager) {{
    this.scene = scene;
    this.qm    = questManager;
    this.trees = new Map();
    for (const quest of questData.quests) {{
      for (const tree of quest.dialogue_trees) {{
        this.trees.set(tree.id, tree);
      }}
    }}
    this.activeTree = null;
    this.currentLineId = null;
    this.events = scene.events;
  }}

  startTree(treeId) {{
    const tree = this.trees.get(treeId);
    if (!tree) return false;
    this.activeTree    = tree;
    this.currentLineId = tree.first_line_id;
    this.events.emit('dialogue:start', tree);
    this._showLine(this.currentLineId);
    return true;
  }}

  _showLine(lineId) {{
    if (!this.activeTree) return;
    const line = this.activeTree.lines[lineId];
    if (!line) {{ this.endDialogue(); return; }}
    this.currentLineId = lineId;
    this.events.emit('dialogue:line', line);
    if (line.auto_advance && line.next_line_id) {{
      this._showLine(line.next_line_id);
    }}
  }}

  choose(choiceId) {{
    if (!this.activeTree || !this.currentLineId) return;
    const line = this.activeTree.lines[this.currentLineId];
    const choice = line?.choices.find(c => c.id === choiceId);
    if (!choice) return;
    if (choice.effect) this._applyEffect(choice.effect);
    if (choice.next_line_id) this._showLine(choice.next_line_id);
    else this.endDialogue();
  }}

  _applyEffect(effect) {{
    const [type, value] = effect.split(':');
    if (type === 'set_flag') this.qm.setFlag(value);
    else if (type === 'give_item') this.events.emit('item:give', value);
    else if (type === 'start_quest') this.qm.activateQuest(value);
  }}

  endDialogue() {{
    const tree = this.activeTree;
    this.activeTree    = null;
    this.currentLineId = null;
    this.events.emit('dialogue:end', tree);
  }}

  isActive() {{ return this.activeTree !== null; }}
}}
"""
    return {
        "src/narrative/QuestManager.js":     manager_js,
        "public/narrative/quest_graph.json": quest_json,
    }


# ── Pygame/Python output ───────────────────────────────────────────────────────

def _pygame_narrative_files(graph: QuestGraph) -> dict[str, str]:
    quest_json = graph.to_json(indent=2)
    manager_py = f'''# Auto-generated by Prosper v5.5 Narrative Generator
# narrative/quest_manager.py — Pygame Narrative System for: {graph.title}

from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Callable


class QuestManager:
    """Runtime quest tracker for pygame games."""

    def __init__(self, data_path: str = "narrative/quest_graph.json"):
        raw = Path(data_path).read_text()
        data = json.loads(raw)
        self.quests: dict[str, dict] = {{q["id"]: q for q in data["quests"]}}
        self.starting_quest_id: str = data["starting_quest_id"]
        self.active: dict[str, dict] = {{}}      # quest_id -> {{quest, progress}}
        self.completed: set[str] = set()
        self.world_flags: set[str] = set()
        self._listeners: dict[str, list[Callable]] = {{}}

    # ── Events ──────────────────────────────────────────────────────────────

    def on(self, event: str, fn: Callable) -> None:
        self._listeners.setdefault(event, []).append(fn)

    def _emit(self, event: str, data: Any = None) -> None:
        for fn in self._listeners.get(event, []):
            fn(data)

    # ── Quest management ─────────────────────────────────────────────────────

    def start(self) -> None:
        self.activate_quest(self.starting_quest_id)

    def activate_quest(self, quest_id: str) -> bool:
        quest = self.quests.get(quest_id)
        if not quest or quest_id in self.active or quest_id in self.completed:
            return False
        for prereq in quest.get("prerequisites", []):
            if prereq not in self.completed:
                return False
        self.active[quest_id] = {{"quest": quest, "progress": {{}}}}
        self._emit("quest_activated", quest)
        return True

    def track_objective(self, obj_type: str, target: str, count: int = 1) -> None:
        for quest_id, state in list(self.active.items()):
            for obj in state["quest"].get("objectives", []):
                if obj["type"] == obj_type and obj["target"] == target:
                    oid = obj["id"]
                    state["progress"][oid] = state["progress"].get(oid, 0) + count
                    self._emit("objective_progress", {{
                        "quest_id": quest_id, "objective_id": oid,
                        "current": state["progress"][oid], "required": obj["count"],
                    }})
                    if state["progress"][oid] >= obj["count"]:
                        self._emit("objective_complete", {{"quest_id": quest_id, "objective_id": oid}})
            self._check_complete(quest_id, state)

    def _check_complete(self, quest_id: str, state: dict) -> None:
        quest = state["quest"]
        required = [o for o in quest.get("objectives", []) if not o.get("optional")]
        if all(state["progress"].get(o["id"], 0) >= o["count"] for o in required):
            self.complete_quest(quest_id)

    def complete_quest(self, quest_id: str) -> None:
        state = self.active.pop(quest_id, None)
        if not state:
            return
        self.completed.add(quest_id)
        quest = state["quest"]
        for next_id in quest.get("next_quests", []):
            self.activate_quest(next_id)
        self._emit("quest_complete", {{"quest": quest, "reward": quest.get("reward", {{}})}})

    def set_flag(self, flag: str) -> None:
        self.world_flags.add(flag)
        self._emit("flag_set", flag)

    def has_flag(self, flag: str) -> bool:
        return flag in self.world_flags

    def save(self) -> dict:
        return {{
            "active":    [
                {{"id": qid, "progress": s["progress"]}}
                for qid, s in self.active.items()
            ],
            "completed": list(self.completed),
            "flags":     list(self.world_flags),
        }}

    def load(self, data: dict) -> None:
        self.completed   = set(data.get("completed", []))
        self.world_flags = set(data.get("flags", []))
        for entry in data.get("active", []):
            qid = entry["id"]
            if qid in self.quests:
                self.active[qid] = {{"quest": self.quests[qid], "progress": entry.get("progress", {{}})}}


class DialogueManager:
    """Runtime dialogue engine for pygame games. Render lines using your UI layer."""

    def __init__(self, quest_manager: QuestManager, data_path: str = "narrative/quest_graph.json"):
        raw = Path(data_path).read_text()
        data = json.loads(raw)
        self.qm = quest_manager
        self.trees: dict[str, dict] = {{}}
        for quest in data.get("quests", []):
            for tree in quest.get("dialogue_trees", []):
                self.trees[tree["id"]] = tree
        self.active_tree: dict | None = None
        self.current_line_id: str | None = None
        self._listeners: dict[str, list[Callable]] = {{}}

    def on(self, event: str, fn: Callable) -> None:
        self._listeners.setdefault(event, []).append(fn)

    def _emit(self, event: str, data: Any = None) -> None:
        for fn in self._listeners.get(event, []):
            fn(data)

    def start_tree(self, tree_id: str) -> bool:
        tree = self.trees.get(tree_id)
        if not tree:
            return False
        self.active_tree = tree
        self.current_line_id = tree["first_line_id"]
        self._emit("dialogue_start", tree)
        self._show_line(self.current_line_id)
        return True

    def _show_line(self, line_id: str) -> None:
        if not self.active_tree:
            return
        line = self.active_tree["lines"].get(line_id)
        if not line:
            self.end_dialogue()
            return
        self.current_line_id = line_id
        self._emit("dialogue_line", line)
        if line.get("auto_advance") and line.get("next_line_id"):
            self._show_line(line["next_line_id"])

    def choose(self, choice_id: str) -> None:
        if not self.active_tree or not self.current_line_id:
            return
        line = self.active_tree["lines"].get(self.current_line_id, {{}})
        choice = next((c for c in line.get("choices", []) if c["id"] == choice_id), None)
        if not choice:
            return
        if choice.get("effect"):
            self._apply_effect(choice["effect"])
        if choice.get("next_line_id"):
            self._show_line(choice["next_line_id"])
        else:
            self.end_dialogue()

    def _apply_effect(self, effect: str) -> None:
        if ":" in effect:
            typ, val = effect.split(":", 1)
            if typ == "set_flag":
                self.qm.set_flag(val)
            elif typ == "start_quest":
                self.qm.activate_quest(val)
            self._emit("effect_applied", {{"type": typ, "value": val}})

    def end_dialogue(self) -> None:
        tree = self.active_tree
        self.active_tree = None
        self.current_line_id = None
        self._emit("dialogue_end", tree)

    def is_active(self) -> bool:
        return self.active_tree is not None

    @property
    def current_line(self) -> dict | None:
        if not self.active_tree or not self.current_line_id:
            return None
        return self.active_tree["lines"].get(self.current_line_id)
'''
    return {
        "narrative/quest_manager.py":      manager_py,
        "narrative/quest_graph.json":      quest_json,
    }
