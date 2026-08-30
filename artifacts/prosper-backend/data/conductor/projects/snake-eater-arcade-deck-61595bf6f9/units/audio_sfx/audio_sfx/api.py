import base64
from fastapi import FastAPI, HTTPException
from .models import SoundRequest, SoundResponse, SoundType
from .services import generate_sound

app = FastAPI(title="Audio SFX Service", version="1.0.0")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/generate", response_model=SoundResponse)
def generate_sound_endpoint(request: SoundRequest):
    try:
        wav_bytes = generate_sound(request)
        wav_base64 = base64.b64encode(wav_bytes).decode('utf-8')
        return SoundResponse(
            sound_type=request.sound_type,
            duration=request.duration,
            frequency=request.frequency,
            volume=request.volume,
            wav_base64=wav_base64
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))