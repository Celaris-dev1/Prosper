"""
core/narrative_quest_graph.py — Quest Graph Data Model
=======================================================
Prosper v5.5 — Narrative & Dialogue System

Full dataclass model for quest graphs, objectives, dialogue trees, and NPC
conversations. Supports YAML and dict serialization for both LLM generation
and runtime consumption by the Godot / Roblox runtimes.

Key types
---------
  Objective      — a single trackable goal (kill / collect / talk / reach / deliver)
  Reward         — XP, gold, items, faction reputation
  DialogueLine   — a single NPC utterance with optional player choices
  DialogueTree   — branching conversation rooted at a first_line_id
  QuestNode      — a full quest: giver, objectives, reward, dialogue trees, branches
  QuestGraph     — the complete narrative graph for a game (title, genre, all quests)
"""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from typing import Any

try:
    import yaml as _yaml
    _HAS_YAML = True
except ImportError:
    _HAS_YAML = False


# ── Objective ────────────────────────────────────────────────────────────────

OBJECTIVE_TYPES = frozenset({
    "kill", "collect", "talk", "reach", "deliver",
    "craft", "escort", "survive", "protect", "activate",
})


@dataclass
class Objective:
    id: str
    description: str
    type: str               # one of OBJECTIVE_TYPES
    target: str             # entity name / item / location
    count: int = 1
    optional: bool = False
    hint: str = ""          # shown to the player as a quest hint

    @classmethod
    def from_dict(cls, d: dict) -> "Objective":
        return cls(
            id          = d.get("id", str(uuid.uuid4())[:8]),
            description = d["description"],
            type        = d.get("type", "kill"),
            target      = d.get("target", ""),
            count       = int(d.get("count", 1)),
            optional    = bool(d.get("optional", False)),
            hint        = d.get("hint", ""),
        )

    def to_dict(self) -> dict:
        return {
            "id":          self.id,
            "description": self.description,
            "type":        self.type,
            "target":      self.target,
            "count":       self.count,
            "optional":    self.optional,
            "hint":        self.hint,
        }


# ── Reward ───────────────────────────────────────────────────────────────────

@dataclass
class Reward:
    xp: int = 0
    gold: int = 0
    items: list[str] = field(default_factory=list)
    reputation: dict[str, int] = field(default_factory=dict)
    unlock_quests: list[str] = field(default_factory=list)  # quest IDs unlocked on completion

    @classmethod
    def from_dict(cls, d: dict) -> "Reward":
        return cls(
            xp            = int(d.get("xp", 0)),
            gold          = int(d.get("gold", 0)),
            items         = list(d.get("items", [])),
            reputation    = dict(d.get("reputation", {})),
            unlock_quests = list(d.get("unlock_quests", [])),
        )

    def to_dict(self) -> dict:
        return {
            "xp":            self.xp,
            "gold":          self.gold,
            "items":         self.items,
            "reputation":    self.reputation,
            "unlock_quests": self.unlock_quests,
        }


# ── Dialogue ─────────────────────────────────────────────────────────────────

@dataclass
class PlayerChoice:
    id: str
    text: str                  # what the player says / clicks
    next_line_id: str          # ID of the next DialogueLine (or "" to end)
    condition: str = ""        # optional expression checked at runtime (e.g. "has_item:sword")
    effect: str = ""           # optional side-effect (e.g. "give_item:key", "set_flag:met_mayor")

    @classmethod
    def from_dict(cls, d: dict) -> "PlayerChoice":
        return cls(
            id           = d.get("id", str(uuid.uuid4())[:8]),
            text         = d["text"],
            next_line_id = d.get("next_line_id", ""),
            condition    = d.get("condition", ""),
            effect       = d.get("effect", ""),
        )

    def to_dict(self) -> dict:
        return {
            "id":           self.id,
            "text":         self.text,
            "next_line_id": self.next_line_id,
            "condition":    self.condition,
            "effect":       self.effect,
        }


@dataclass
class DialogueLine:
    id: str
    speaker: str                     # NPC name (or "PLAYER" for player lines)
    text: str                        # what is said
    emotion: str = "neutral"         # neutral | happy | sad | angry | fearful | excited
    auto_advance: bool = False       # skip player choices, advance to next_line_id automatically
    next_line_id: str = ""           # used when auto_advance is True
    choices: list[PlayerChoice] = field(default_factory=list)
    sound_key: str = ""              # optional audio cue
    portrait_key: str = ""          # optional portrait sprite key

    @classmethod
    def from_dict(cls, d: dict) -> "DialogueLine":
        return cls(
            id           = d.get("id", str(uuid.uuid4())[:8]),
            speaker      = d.get("speaker", "NPC"),
            text         = d["text"],
            emotion      = d.get("emotion", "neutral"),
            auto_advance = bool(d.get("auto_advance", False)),
            next_line_id = d.get("next_line_id", ""),
            choices      = [PlayerChoice.from_dict(c) for c in d.get("choices", [])],
            sound_key    = d.get("sound_key", ""),
            portrait_key = d.get("portrait_key", ""),
        )

    def to_dict(self) -> dict:
        return {
            "id":           self.id,
            "speaker":      self.speaker,
            "text":         self.text,
            "emotion":      self.emotion,
            "auto_advance": self.auto_advance,
            "next_line_id": self.next_line_id,
            "choices":      [c.to_dict() for c in self.choices],
            "sound_key":    self.sound_key,
            "portrait_key": self.portrait_key,
        }


@dataclass
class DialogueTree:
    id: str
    npc_name: str
    context: str              # "quest_start" | "quest_complete" | "ambient" | "merchant" | etc.
    first_line_id: str
    lines: dict[str, DialogueLine] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: dict) -> "DialogueTree":
        lines = {
            lid: DialogueLine.from_dict(ld)
            for lid, ld in d.get("lines", {}).items()
        }
        return cls(
            id            = d.get("id", str(uuid.uuid4())[:8]),
            npc_name      = d.get("npc_name", "NPC"),
            context       = d.get("context", "ambient"),
            first_line_id = d.get("first_line_id", ""),
            lines         = lines,
        )

    def to_dict(self) -> dict:
        return {
            "id":            self.id,
            "npc_name":      self.npc_name,
            "context":       self.context,
            "first_line_id": self.first_line_id,
            "lines":         {lid: l.to_dict() for lid, l in self.lines.items()},
        }

    def line_count(self) -> int:
        return len(self.lines)


# ── Quest Node ───────────────────────────────────────────────────────────────

@dataclass
class QuestNode:
    id: str
    title: str
    description: str               # shown in the quest log
    giver_npc: str                 # NPC who gives this quest
    objectives: list[Objective] = field(default_factory=list)
    reward: Reward = field(default_factory=Reward)
    prerequisites: list[str] = field(default_factory=list)   # quest IDs required first
    next_quests: list[str] = field(default_factory=list)      # quest IDs unlocked on completion
    dialogue_trees: list[DialogueTree] = field(default_factory=list)
    genre_tags: list[str] = field(default_factory=list)
    is_main_quest: bool = False
    branch_conditions: list[dict] = field(default_factory=list)
    # branch_conditions: [{"condition": "has_item:key", "then_quest": "q_secret"}]

    @classmethod
    def from_dict(cls, d: dict) -> "QuestNode":
        return cls(
            id                = d.get("id", str(uuid.uuid4())[:8]),
            title             = d["title"],
            description       = d.get("description", ""),
            giver_npc         = d.get("giver_npc", "NPC"),
            objectives        = [Objective.from_dict(o) for o in d.get("objectives", [])],
            reward            = Reward.from_dict(d.get("reward", {})),
            prerequisites     = list(d.get("prerequisites", [])),
            next_quests       = list(d.get("next_quests", [])),
            dialogue_trees    = [DialogueTree.from_dict(t) for t in d.get("dialogue_trees", [])],
            genre_tags        = list(d.get("genre_tags", [])),
            is_main_quest     = bool(d.get("is_main_quest", False)),
            branch_conditions = list(d.get("branch_conditions", [])),
        )

    def to_dict(self) -> dict:
        return {
            "id":                self.id,
            "title":             self.title,
            "description":       self.description,
            "giver_npc":         self.giver_npc,
            "objectives":        [o.to_dict() for o in self.objectives],
            "reward":            self.reward.to_dict(),
            "prerequisites":     self.prerequisites,
            "next_quests":       self.next_quests,
            "dialogue_trees":    [t.to_dict() for t in self.dialogue_trees],
            "genre_tags":        self.genre_tags,
            "is_main_quest":     self.is_main_quest,
            "branch_conditions": self.branch_conditions,
        }


# ── Quest Graph ──────────────────────────────────────────────────────────────

@dataclass
class QuestGraph:
    title: str
    genre: str
    platform: str
    starting_quest_id: str
    quests: list[QuestNode] = field(default_factory=list)
    global_npcs: list[str] = field(default_factory=list)
    world_flags: list[str] = field(default_factory=list)  # global state flags tracked at runtime

    # ── Accessors ──────────────────────────────────────────────────────────────

    def get_quest(self, quest_id: str) -> QuestNode | None:
        for q in self.quests:
            if q.id == quest_id:
                return q
        return None

    def main_quests(self) -> list[QuestNode]:
        return [q for q in self.quests if q.is_main_quest]

    def side_quests(self) -> list[QuestNode]:
        return [q for q in self.quests if not q.is_main_quest]

    def all_dialogue_trees(self) -> list[DialogueTree]:
        trees = []
        for q in self.quests:
            trees.extend(q.dialogue_trees)
        return trees

    def all_npcs(self) -> list[str]:
        npcs = set(self.global_npcs)
        for q in self.quests:
            npcs.add(q.giver_npc)
        return sorted(npcs)

    # ── Serialisation ─────────────────────────────────────────────────────────

    def to_dict(self) -> dict[str, Any]:
        return {
            "title":            self.title,
            "genre":            self.genre,
            "platform":         self.platform,
            "starting_quest_id": self.starting_quest_id,
            "quests":           [q.to_dict() for q in self.quests],
            "global_npcs":      self.global_npcs,
            "world_flags":      self.world_flags,
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    def to_yaml(self) -> str:
        if _HAS_YAML:
            return _yaml.dump(self.to_dict(), allow_unicode=True, sort_keys=False)
        return self.to_json(indent=2)

    @classmethod
    def from_dict(cls, d: dict) -> "QuestGraph":
        return cls(
            title             = d.get("title", "Untitled"),
            genre             = d.get("genre", "rpg"),
            platform          = d.get("platform", "godot+gdscript"),
            starting_quest_id = d.get("starting_quest_id", ""),
            quests            = [QuestNode.from_dict(q) for q in d.get("quests", [])],
            global_npcs       = list(d.get("global_npcs", [])),
            world_flags       = list(d.get("world_flags", [])),
        )

    @classmethod
    def from_json(cls, s: str) -> "QuestGraph":
        return cls.from_dict(json.loads(s))

    # ── Stats ──────────────────────────────────────────────────────────────────

    def stats(self) -> dict[str, int]:
        trees = self.all_dialogue_trees()
        total_lines = sum(t.line_count() for t in trees)
        return {
            "total_quests":     len(self.quests),
            "main_quests":      len(self.main_quests()),
            "side_quests":      len(self.side_quests()),
            "total_npcs":       len(self.all_npcs()),
            "dialogue_trees":   len(trees),
            "total_lines":      total_lines,
            "world_flags":      len(self.world_flags),
        }
