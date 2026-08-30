"""FastAPI endpoints for the design subagent."""

from fastapi import FastAPI, HTTPException, Query

from .models import DesignSpec, Genre
from .services import generate_design_spec, list_genres

app = FastAPI(
    title="Design Subagent API",
    description="Provides genre-aware design specifications for the Snake Eater Arcade Deck.",
    version="1.0.0",
)


@app.get("/health")
def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/genres")
def get_genres() -> list[str]:
    """List all supported genres."""
    return list_genres()


@app.get("/design/{genre}", response_model=DesignSpec)
def get_design(genre: Genre) -> DesignSpec:
    """Get a design specification for a given genre.

    Args:
        genre: The genre name (must be one of the supported genres).

    Returns:
        DesignSpec for the genre.

    Raises:
        HTTPException 404 if the genre is not found.
    """
    try:
        return generate_design_spec(genre)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/design", response_model=DesignSpec)
def get_design_with_query(
    genre: Genre = Query(..., description="Genre name"),
) -> DesignSpec:
    """Get a design specification using a query parameter.

    This is an alternative to the path parameter endpoint for clients that
    prefer query strings.
    """
    try:
        return generate_design_spec(genre)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc