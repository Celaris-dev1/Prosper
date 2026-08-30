from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from .models import DesignSpec
from .services import generate_design, get_supported_genres

app = FastAPI(
    title="Design Subagent API",
    description="Provides genre-aware design specifications for Coin Rush P1.",
    version="1.0.0",
)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/design/{genre}", response_model=DesignSpec)
async def get_design(genre: str):
    """
    Get a design specification for a given genre.

    Args:
        genre: The game genre (e.g., 'platformer', 'sci-fi', 'fantasy').

    Returns:
        A DesignSpec object serialized as JSON.

    Raises:
        HTTPException 404: If the genre is not supported.
    """
    try:
        spec = generate_design(genre)
        return spec
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.get("/genres")
async def list_genres():
    """List all supported genres."""
    return {"genres": get_supported_genres()}