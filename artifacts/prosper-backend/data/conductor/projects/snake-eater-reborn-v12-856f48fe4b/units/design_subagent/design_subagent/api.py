"""FastAPI endpoints for the Design Subagent."""

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from .models import DesignSpec
from .services import DesignService

app = FastAPI(title="Design Subagent API", version="1.0.0")

service = DesignService()


class DesignRequest(BaseModel):
    """Request body for design spec generation."""

    genre: str = Field(..., min_length=1, max_length=50, description="Game genre")


class DesignResponse(BaseModel):
    """Response body containing the design spec."""

    spec: DesignSpec


@app.get("/health")
def health() -> dict:
    """Health check endpoint."""
    return {"status": "ok"}


@app.post("/design-spec", response_model=DesignResponse)
def get_design_spec(request: DesignRequest) -> DesignResponse:
    """Generate a design spec for the given genre."""
    try:
        spec = service.generate(request.genre)
    except Exception as exc:  # pragma: no cover - defensive
        raise HTTPException(status_code=500, detail="Internal error generating design spec") from exc
    return DesignResponse(spec=spec)