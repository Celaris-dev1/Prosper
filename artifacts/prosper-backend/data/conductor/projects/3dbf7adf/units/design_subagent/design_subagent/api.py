"""FastAPI endpoints for the design subagent."""

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from .models import DesignConfig
from .services import DesignService

app = FastAPI(title="Design Subagent API", version="1.0.0")
service = DesignService()


class GenreRequest(BaseModel):
    """Request body for design generation."""

    genre: str = Field(..., min_length=1, max_length=50, description="Game genre")


@app.post(
    "/design",
    response_model=DesignConfig,
    status_code=status.HTTP_200_OK,
    summary="Generate a design configuration",
)
async def generate_design(request: GenreRequest) -> DesignConfig:
    """Return a complete design config for the requested genre."""
    try:
        return service.generate(request.genre)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@app.get("/health", status_code=status.HTTP_200_OK, summary="Health check")
async def health_check() -> dict:
    """Simple health check endpoint."""
    return {"status": "ok"}