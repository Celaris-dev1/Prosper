"""
FastAPI endpoints for the Design Subagent service.
"""

from fastapi import FastAPI, HTTPException, Query

from .models import DesignSpec
from .services import generate_design, list_genres

app = FastAPI(
    title="Design Subagent API",
    description="Provides genre-aware design specifications for Snake Eater Reborn.",
    version="1.0.0",
)


@app.get("/health")
async def health() -> dict:
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/genres")
async def get_genres() -> dict:
    """List supported genres."""
    return {"genres": list_genres()}


@app.get("/design", response_model=DesignSpec)
async def get_design(
    genre: str = Query(..., description="Game genre (e.g., snake, arcade, retro)"),
) -> DesignSpec:
    """
    Get a design specification for a given genre.

    Args:
        genre: The genre name.

    Returns:
        DesignSpec: The design specification.

    Raises:
        HTTPException: 400 if genre is invalid.
    """
    try:
        return generate_design(genre)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))