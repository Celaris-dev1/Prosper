from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import Response
from .models import SoundType
from .services import AudioSfxService

router = APIRouter(prefix="/audio/sfx", tags=["audio"])

def get_service() -> AudioSfxService:
    return AudioSfxService()

@router.get("")
def list_sounds(service: AudioSfxService = Depends(get_service)):
    return {"sounds": [sound.value for sound in SoundType]}

@router.get("/{sound_type}")
def get_sound(sound_type: SoundType, service: AudioSfxService = Depends(get_service)):
    try:
        wav_bytes = service.generate_sound(sound_type)
    except ValueError:
        raise HTTPException(status_code=404, detail="Sound type not found")
    return Response(content=wav_bytes, media_type="audio/wav")