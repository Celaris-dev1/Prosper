"""
routes/gdd_ingestor.py
=======================
POST /game/ingest-gdd — accepts a GDD file upload or raw text body and returns
a fully structured GDDBuildSpec + detected GameGenreProfile in JSON.
"""
from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel, Field

from core.gdd_parser import GDDBuildSpec, parse_gdd
from core.game_genre_profile import GameGenreProfile, profile_from_gdd, detect_genre

logger = logging.getLogger("prosper.gdd_ingestor")

router = APIRouter(prefix="/game", tags=["Game Dev — GDD"])


# ── Request / Response schemas ────────────────────────────────────────────────

class IngestTextRequest(BaseModel):
    text: str = Field(..., min_length=50, description="Raw GDD text content")
    filename: str = Field("gdd.txt", description="Original filename (used for title hint)")
    genre_override: Optional[str] = Field(
        None,
        description="Force a specific genre: space_mmo | fantasy_mmorpg | sci_fi_shooter | "
                    "battle_royale | city_builder_4x | moba | survival | card_game"
    )


class GenreProfileOut(BaseModel):
    genre: str
    world_persistence: bool
    has_economy: bool
    has_crafting: bool
    has_factions: bool
    has_pvp: bool
    has_pve: bool
    combat_style: str
    server_arch: str
    frontend_engine: str
    num_backend_services: int
    backend_services: list[str]
    ui_screens: list[str]
    max_concurrent_players: int
    uses_websocket: bool
    simulation_tick_ms: int


class GDDIngestResponse(BaseModel):
    success: bool
    title: str
    genre: str
    genre_profile: GenreProfileOut
    description: str
    ship_classes_count: int
    unit_classes_count: int
    combat_formulas_count: int
    economy_rules_count: int
    server_services_count: int
    ui_screens_count: int
    max_players: int
    tick_rate_ms: int
    spec_json: dict


# ── Helper ────────────────────────────────────────────────────────────────────

def _profile_to_out(p: GameGenreProfile) -> GenreProfileOut:
    return GenreProfileOut(
        genre=p.genre,
        world_persistence=p.world_persistence,
        has_economy=p.has_economy,
        has_crafting=p.has_crafting,
        has_factions=p.has_factions,
        has_pvp=p.has_pvp,
        has_pve=p.has_pve,
        combat_style=p.combat_style,
        server_arch=p.server_arch,
        frontend_engine=p.frontend_engine,
        num_backend_services=p.num_backend_services,
        backend_services=p.backend_services,
        ui_screens=p.ui_screens,
        max_concurrent_players=p.max_concurrent_players,
        uses_websocket=p.uses_websocket,
        simulation_tick_ms=p.simulation_tick_ms,
    )


def _spec_to_response(spec: GDDBuildSpec) -> GDDIngestResponse:
    profile = spec.genre_profile
    if profile is None:
        profile = profile_from_gdd(spec.description or "")
    return GDDIngestResponse(
        success=True,
        title=spec.title,
        genre=spec.genre,
        genre_profile=_profile_to_out(profile),
        description=spec.description,
        ship_classes_count=len(spec.ship_classes),
        unit_classes_count=len(spec.unit_classes),
        combat_formulas_count=len(spec.combat_formulas),
        economy_rules_count=len(spec.economy_rules),
        server_services_count=len(spec.server_services),
        ui_screens_count=len(spec.ui_screens),
        max_players=spec.max_players,
        tick_rate_ms=spec.tick_rate_ms,
        spec_json=spec.to_dict(),
    )


# ── Routes ────────────────────────────────────────────────────────────────────

@router.post(
    "/ingest-gdd",
    response_model=GDDIngestResponse,
    summary="Ingest a Game Design Document",
    description=(
        "Upload a GDD file (txt, md, pdf text) or POST raw text. "
        "Returns a fully structured GDDBuildSpec with detected genre profile, "
        "ship/unit classes, combat formulas, economy rules, server architecture, "
        "and UI screen plan. Runs LLM extraction per section."
    ),
)
async def ingest_gdd_file(
    file: UploadFile = File(..., description="GDD file (.txt or .md)"),
    genre_override: Optional[str] = Form(None),
) -> GDDIngestResponse:
    """
    Upload endpoint — accepts multipart/form-data with a GDD file.
    """
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="No filename provided")
    if file.size and file.size > 5 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            detail="GDD file must be under 5 MB")

    raw = await file.read()
    try:
        text = raw.decode("utf-8", errors="replace")
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail=f"Could not decode file: {e}")

    if len(text.strip()) < 50:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail="GDD text is too short (minimum 50 characters)")

    logger.info("GDD ingest: file=%s size=%d genre_override=%s",
                file.filename, len(text), genre_override)

    try:
        spec = await parse_gdd(text, filename=file.filename)
    except Exception as e:
        logger.exception("GDD parse failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail=f"GDD parse error: {e}")

    if genre_override and spec.genre_profile:
        spec.genre_profile.genre = genre_override  # type: ignore

    return _spec_to_response(spec)


@router.post(
    "/ingest-gdd/text",
    response_model=GDDIngestResponse,
    summary="Ingest GDD from raw text",
    description="POST JSON with `text` field containing the full GDD. Useful for programmatic ingestion.",
)
async def ingest_gdd_text(body: IngestTextRequest) -> GDDIngestResponse:
    """
    JSON endpoint — POST {"text": "...", "filename": "...", "genre_override": "..."}
    """
    logger.info("GDD text ingest: filename=%s length=%d", body.filename, len(body.text))
    try:
        spec = await parse_gdd(body.text, filename=body.filename)
    except Exception as e:
        logger.exception("GDD parse failed (text endpoint)")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail=f"GDD parse error: {e}")

    if body.genre_override and spec.genre_profile:
        spec.genre_profile.genre = body.genre_override  # type: ignore

    return _spec_to_response(spec)


@router.post(
    "/detect-genre",
    summary="Quick genre detection (no LLM)",
    description="Runs keyword-based genre detection only — fast, no LLM call.",
)
async def detect_genre_only(body: IngestTextRequest) -> dict:
    genre = detect_genre(body.text)
    profile = profile_from_gdd(body.text,
                               overrides={"genre": body.genre_override} if body.genre_override else None)
    return {
        "detected_genre": genre,
        "profile": profile.to_conductor_context(),
    }
