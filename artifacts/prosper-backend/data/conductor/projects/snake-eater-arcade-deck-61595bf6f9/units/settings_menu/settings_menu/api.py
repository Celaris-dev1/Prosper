from fastapi import APIRouter, Depends
from .models import Settings, SettingsUpdate
from .services import SettingsService

router = APIRouter(prefix="/settings", tags=["settings"])

_service = SettingsService()


def get_service() -> SettingsService:
    return _service


@router.get("", response_model=Settings)
async def get_settings(service: SettingsService = Depends(get_service)):
    return service.get_settings()


@router.put("", response_model=Settings)
async def update_settings(
    update: SettingsUpdate, service: SettingsService = Depends(get_service)
):
    return service.update_settings(update)


@router.post("/reset", response_model=Settings)
async def reset_settings(service: SettingsService = Depends(get_service)):
    return service.reset_settings()