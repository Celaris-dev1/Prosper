"""
routes/narrative.py — Narrative & Dialogue System HTTP API
==========================================================
Prosper v5.5 — Narrative & Dialogue System

Endpoints
---------
  POST /narrative/generate          — generate a full quest graph + all runtime files
  POST /narrative/quest-graph       — generate only the quest graph JSON (no runtime files)
  POST /narrative/dialogue-tree     — generate a single dialogue tree for a given NPC
  GET  /narrative/genres            — list genres that support narrative systems
  GET  /narrative/platforms         — list platforms with narrative runtime support
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from core.narrative_generator import (
    generate_narrative_files,
    generate_quest_graph,
    NARRATIVE_GENRES,
    _quest_count_for_genre,
)
from core.narrative_quest_graph import QuestGraph

logger = logging.getLogger("prosper.routes.narrative")
router = APIRouter()


# ── Request / Response models ─────────────────────────────────────────────────

class GenerateNarrativeRequest(BaseModel):
    title:       str = Field(...,  description="Game title")
    genre:       str = Field(...,  description="Game genre (rpg, horror, survival, …)")
    platform:    str = Field(...,  description="Target platform (godot+gdscript, roblox+lua, phaser+js, …)")
    description: str = Field("",  description="One-paragraph game description")
    n_quests:    int = Field(0,   description="Number of quests to generate (0 = auto by genre)")
    include_files: bool = Field(True, description="Return runtime source files in the response")


class QuestGraphOnlyRequest(BaseModel):
    title:       str = Field(...)
    genre:       str = Field(...)
    platform:    str = Field("godot+gdscript")
    description: str = Field("")
    n_quests:    int = Field(0)


class DialogueTreeRequest(BaseModel):
    npc_name:    str = Field(...,  description="NPC name")
    genre:       str = Field("rpg", description="Game genre")
    context:     str = Field("ambient", description="Dialogue context: quest_start|quest_complete|ambient|merchant")
    world_context: str = Field("", description="Brief world/situation description for the LLM")


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/generate")
async def generate_narrative(req: GenerateNarrativeRequest) -> dict[str, Any]:
    """
    Generate a complete narrative system for a game.

    Returns:
      - quest_graph:  the full QuestGraph as a JSON dict
      - stats:        counts of quests, NPCs, dialogue lines, etc.
      - files:        {path: content} dict of all runtime source files
                      (only if include_files=True)
    """
    game_spec = {
        "title":       req.title,
        "genre":       req.genre,
        "platform":    req.platform,
        "description": req.description,
    }
    try:
        if req.include_files:
            files = await generate_narrative_files(game_spec)
            # Also get the graph object for the response (was generated inside generate_narrative_files)
            # Re-generate or parse from quest_graph.json
            raw = files.get("narrative/quest_graph.json", "{}")
            graph = QuestGraph.from_json(raw)
        else:
            n = req.n_quests or None
            graph = await generate_quest_graph(
                req.title, req.genre, req.platform, req.description, n_quests=n
            )
            files = {}
    except Exception as e:
        logger.exception("[Narrative] /generate failed")
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "quest_graph": graph.to_dict(),
        "stats":       graph.stats(),
        "file_count":  len(files),
        "files":       files if req.include_files else {},
    }


@router.post("/quest-graph")
async def quest_graph_only(req: QuestGraphOnlyRequest) -> dict[str, Any]:
    """Generate and return only the quest graph as structured JSON (no runtime files)."""
    n = req.n_quests or None
    try:
        graph = await generate_quest_graph(
            req.title, req.genre, req.platform, req.description, n_quests=n
        )
    except Exception as e:
        logger.exception("[Narrative] /quest-graph failed")
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "quest_graph": graph.to_dict(),
        "stats":       graph.stats(),
        "yaml":        graph.to_yaml(),
    }


@router.post("/dialogue-tree")
async def generate_single_dialogue_tree(req: DialogueTreeRequest) -> dict[str, Any]:
    """Generate a single dialogue tree for a named NPC."""
    from core.narrative_generator import _generate_ambient_dialogue
    try:
        tree = await _generate_ambient_dialogue(
            npc_name=req.npc_name,
            genre=req.genre,
            world_context=req.world_context or f"A {req.genre} game world",
        )
    except Exception as e:
        logger.exception("[Narrative] /dialogue-tree failed")
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "tree":       tree.to_dict(),
        "line_count": tree.line_count(),
    }


@router.get("/genres")
async def list_narrative_genres() -> dict[str, Any]:
    """List all genres that have first-class narrative system support."""
    genres = []
    for g in sorted(NARRATIVE_GENRES):
        genres.append({
            "genre":          g,
            "default_quests": _quest_count_for_genre(g),
        })
    return {"genres": genres, "count": len(genres)}


@router.get("/platforms")
async def list_narrative_platforms() -> dict[str, Any]:
    """List all platforms with generated narrative runtime files."""
    return {
        "platforms": [
            {
                "id":          "godot+gdscript",
                "name":        "Godot 4 (GDScript)",
                "runtime_files": [
                    "addons/narrative/DialogueManager.gd",
                    "addons/narrative/QuestManager.gd",
                    "addons/narrative/DialogueLine.gd",
                    "addons/narrative/NarrativeState.gd",
                    "ui/DialogueBox.gd",
                    "ui/QuestLog.gd",
                    "ui/DialogueBox.tscn",
                    "ui/QuestLog.tscn",
                    "narrative/quest_data.tres",
                    "narrative/quest_graph.json",
                ],
            },
            {
                "id":          "roblox+lua",
                "name":        "Roblox (Luau)",
                "runtime_files": [
                    "ServerScriptService/NarrativeServer/QuestManager.server.lua",
                    "ServerScriptService/NarrativeServer/DialogueManager.server.lua",
                    "StarterPlayerScripts/NarrativeClient/QuestClient.client.lua",
                    "StarterPlayerScripts/NarrativeClient/DialogueClient.client.lua",
                    "ReplicatedStorage/NarrativeData/NarrativeData.lua",
                    "ReplicatedStorage/NarrativeData/QuestData.lua",
                    "ReplicatedStorage/NarrativeData/Remotes.lua",
                    "narrative/quest_graph.json",
                ],
            },
            {
                "id":          "phaser+js",
                "name":        "Phaser 3 (JavaScript)",
                "runtime_files": [
                    "src/narrative/QuestManager.js",
                    "public/narrative/quest_graph.json",
                ],
            },
            {
                "id":          "pygame+python",
                "name":        "Pygame (Python)",
                "runtime_files": [
                    "narrative/quest_manager.py",
                    "narrative/quest_graph.json",
                ],
            },
        ]
    }
