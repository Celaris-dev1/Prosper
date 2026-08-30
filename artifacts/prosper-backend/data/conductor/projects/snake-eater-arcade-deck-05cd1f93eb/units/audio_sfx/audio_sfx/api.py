from fastapi import APIRouter, HTTPException, Depends, status
from .models import SoundEffectRequest, SoundEffectResponse
from .services import AudioSfxService

router = APIRouter(prefix="/api/sfx", tags=["sfx"])

# Dependency to get service instance (singleton)
_service = AudioSfxService()

def get_service() -> AudioSfxService:
    return _service

@router.post("/generate", response_model=SoundEffectResponse, status_code=status.HTTP_201_CREATED)
async def generate_sound_effect(
    request: SoundEffectRequest,
    service: AudioSfxService = Depends(get_service),
):
    """Generate a new sound effect."""
    return service.generate(request)

@router.get("/{effect_id}", response_model=SoundEffectResponse)
async def get_sound_effect(
    effect_id: str,
    service: AudioSfxService = Depends(get_service),
):
    """Retrieve a generated sound effect by ID."""
    effect = service.get(effect_id)
    if effect is None:
        raise HTTPException(status_code=404, detail="Sound effect not found")
    return effect

@router.get("/", response_model=list[SoundEffectResponse])
async def list_sound_effects(
    service: AudioSfxService = Depends(get_service),
):
    """List all generated sound effects."""
    return service.list()