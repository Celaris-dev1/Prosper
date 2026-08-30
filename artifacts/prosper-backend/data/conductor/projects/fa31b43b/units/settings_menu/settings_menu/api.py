"""FastAPI router for settings endpoints."""

from fastapi import APIRouter, HTTPException, status

from .models import Settings
from .services import (
    SettingsNotFoundError,
    SettingsService,
    SettingsValidationError,
)

router = APIRouter(prefix="/api/settings", tags=["settings"])

# Service instance (could be injected via dependency in a real app)
service = SettingsService()


@router.get("", response_model=Settings)
def get_settings() -> Settings:
    """Retrieve current settings (or defaults if not set)."""
    return service.get_or_default()


@router.put("", response_model=Settings)
def update_settings(updates: dict) -> Settings:
    """Update settings with partial data.

    Args:
        updates: JSON object with fields to update.

    Returns:
        Settings: The updated settings.

    Raises:
        HTTPException: If the update data is invalid.
    """
    try:
        return service.update(updates)
    except SettingsValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@router.post("/reset", response_model=Settings)
def reset_settings() -> Settings:
    """Reset settings to defaults."""
    return service.reset()