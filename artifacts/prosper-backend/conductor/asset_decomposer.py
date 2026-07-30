"""
Asset Decomposer — CC4 Phase 1.5
================================
Integrates the game asset pipeline into the Conductor build DAG.

For each entity in ir.entities that needs visual/audio representation,
emits an asset unit into the build DAG. Asset units run FIRST (parallelized),
then code units that reference entity assets depend_on their asset unit.

This replaces the old genre-keyed fixed-prompts approach with entity-driven generation.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from conductor.models import Unit, UnitKind
from conductor.game_spec_ir import GameSpecIR, EntityEntry


def decompose_assets(ir: GameSpecIR) -> List[Unit]:
    """
    For each entity in ir.entities that needs a visual/audio representation,
    emit an asset unit into the build DAG.

    Asset units have:
      - domain = "assets"
      - platform = ir.platforms[0] (primary platform)
      - depends_on = [] (asset units rarely depend on each other)
      - contracts_out = [entity.id] (code units depend on this)
      - patch_budget_override = 2 (per Contract E: asset retries are expensive)

    Roblox-specific: extra["upload_via_open_cloud"] = True
    """
    units: List[Unit] = []
    primary_platform = ir.platforms[0] if ir.platforms else "generic"

    for entity in ir.entities:
        if not (entity.needs_sprite or entity.needs_model_3d or entity.needs_audio):
            continue

        # Determine asset types needed
        asset_types = []
        if entity.needs_sprite:
            asset_types.append("sprite")
        if entity.needs_model_3d:
            asset_types.append("model_3d")
        if entity.needs_audio:
            asset_types.append("audio")

        unit = Unit(
            id=f"asset_{entity.id}",
            title=f"Assets for {entity.name}",
            kind=UnitKind.INFRA,  # Asset generation is infrastructure
            summary=f"Generate {', '.join(asset_types)} for entity '{entity.name}' ({entity.id})",
            deliverables=[f"{entity.id}_{at}" for at in asset_types],
            depends_on=[],  # Asset units are leaf nodes - freely parallelizable
            contracts_in=[],
            contracts_out=[entity.id],  # Code units depend on this contract
            estimated_endpoints=0,
            estimated_files=len(asset_types),
            notes=f"Entity domain: {entity.domain} | Properties: {entity.properties}",
            platform=primary_platform,
            genre=ir.genres[0] if ir.genres else "generic",
            platform_layer="shared",
            output_files=[f"assets/{at}s/{entity.id}.{_ext_for_type(at)}" for at in asset_types],
            patch_budget=2,  # Contract E: asset units get small budget (API calls are expensive)
            verify_after_build=True,
            priority=10,  # Run early - code units depend on these
            description=(
                f"Generate game assets for entity '{entity.name}' (id: {entity.id}). "
                f"Domain: {entity.domain}. Asset types: {', '.join(asset_types)}. "
                f"Visual description: {entity.properties.get('visual_description', entity.name)}. "
                f"Style: {ir.genres[0] if ir.genres else 'generic'} art style."
            ),
        )

        # Roblox-specific: flag for Open Cloud upload
        if primary_platform == "roblox":
            unit.extra = {"upload_via_open_cloud": True}

        units.append(unit)

    return units


def _ext_for_type(asset_type: str) -> str:
    """Return file extension for asset type."""
    mapping = {
        "sprite": "png",
        "model_3d": "glb",
        "audio": "ogg",
    }
    return mapping.get(asset_type, "bin")


def get_entity_asset_dependencies(entity_id: str, ir: GameSpecIR) -> List[str]:
    """
    Given an entity ID, return the asset unit IDs that code units
    referencing this entity should depend_on.

    Used by code decomposers to wire code_unit.depends_on -> asset_unit.
    """
    asset_unit_id = f"asset_{entity_id}"
    # Verify this entity actually has an asset unit
    for entity in ir.entities:
        if entity.id == entity_id and (entity.needs_sprite or entity.needs_model_3d or entity.needs_audio):
            return [asset_unit_id]
    return []


# ──────────────────────────────────────────────────────────────────────────────
# Entity-driven prompt generation (replaces genre-fixed prompts)
# ──────────────────────────────────────────────────────────────────────────────

def build_sprite_prompts(entities: List[EntityEntry], genre_hint: str = "") -> List[dict]:
    """
    Build sprite generation prompts - ONE PER ENTITY.
    Genre is a style modifier, NOT the source of what gets generated.
    """
    prompts = []
    for entity in entities:
        if not entity.needs_sprite:
            continue

        base_desc = entity.properties.get("visual_description", entity.name)
        style = f"in a {genre_hint} art style" if genre_hint else ""
        prompt = f"{base_desc} game sprite {style}, top-down view, transparent background"
        prompts.append({"entity_id": entity.id, "prompt": prompt})

    return prompts


def build_model_prompts(entities: List[EntityEntry], genre_hint: str = "") -> List[dict]:
    """
    Build 3D model generation prompts - ONE PER ENTITY.
    Sloyd.ai-compatible descriptions derived from entity properties.
    """
    prompts = []
    for entity in entities:
        if not entity.needs_model_3d:
            continue

        base_desc = entity.properties.get("visual_description", entity.name)
        # Include key properties for model generation
        props = []
        for key in ["size_class", "role", "faction", "era"]:
            if key in entity.properties:
                props.append(f"{key}: {entity.properties[key]}")
        prop_str = f" ({', '.join(props)})" if props else ""
        style = f" {genre_hint} style" if genre_hint else ""
        prompt = f"{base_desc}{prop_str}, low poly game asset{style}, clean topology"
        prompts.append({"entity_id": entity.id, "prompt": prompt})

    return prompts


def build_audio_prompts(entities: List[EntityEntry], genre_hint: str = "") -> List[dict]:
    """Build audio/SFX prompts - ONE PER ENTITY needing audio."""
    prompts = []
    for entity in entities:
        if not entity.needs_audio:
            continue

        base_desc = entity.properties.get("audio_description", f"{entity.name} sound effects")
        style = f" {genre_hint} genre" if genre_hint else ""
        prompt = f"{base_desc}{style}, game sound effect, clean loopable"
        prompts.append({"entity_id": entity.id, "prompt": prompt})

    return prompts


# ──────────────────────────────────────────────────────────────────────────────
# Roblox Open Cloud upload integration
# ──────────────────────────────────────────────────────────────────────────────

async def upload_asset_to_roblox(asset_manifest: dict) -> Optional[str]:
    """
    Upload generated asset to Roblox via Open Cloud API.
    Returns rbxassetid://... on success, None on failure.
    Called from game_asset_pipeline.py after asset generation.
    """
    import os
    import httpx

    api_key = os.getenv("ROBLOX_OPEN_CLOUD_API_KEY")
    if not api_key:
        return None

    universe_id = os.getenv("ROBLOX_UNIVERSE_ID")
    if not universe_id:
        return None

    asset_type = asset_manifest.get("asset_type")  # "Image", "Model", "Audio"
    file_path = asset_manifest.get("local_path")
    name = asset_manifest.get("name", "Prosper Asset")

    if not file_path or not os.path.exists(file_path):
        return None

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Create asset
            create_resp = await client.post(
                f"https://apis.roblox.com/assets/v1/universes/{universe_id}/assets",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={"assetType": asset_type, "displayName": name, "description": f"Generated by Prosper for {name}"},
            )
            create_resp.raise_for_status()
            asset_id = create_resp.json()["assetId"]

            # Upload file
            with open(file_path, "rb") as f:
                upload_resp = await client.post(
                    f"https://apis.roblox.com/assets/v1/universes/{universe_id}/assets/{asset_id}/versions",
                    headers={"Authorization": f"Bearer {api_key}"},
                    files={"file": (os.path.basename(file_path), f)},
                )
            upload_resp.raise_for_status()

            return f"rbxassetid://{asset_id}"

    except Exception:
        return None