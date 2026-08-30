"""Voice I/O (design: Deployment & providers; deferred per spec §13).

Skeleton deliberately small. Per the architecture assessment (Thrive.txt
lines 273-278) voice is held until the text/gateway loop is proven.
The skeleton is here so the wiring point is fixed and the next pass
fills in the adapters without changing call sites.

Invariants this module MUST preserve:
  - voice never bypasses the policy engine or the approval queue
  - STT is an inbound transform; its result is plain text fed to
    Gateway.handle_inbound, exactly like a terminal keystroke
  - TTS is an outbound transform; it consumes only Notifier events and
    never originates actions
  - wake-word detection is the only stateful piece and it lives OUTSIDE
    the control plane; the always-on listener posts transcribed text
    only after a positive wake event
"""
from __future__ import annotations

import logging
from typing import AsyncIterator

LOG = logging.getLogger("thrive.voice")


class VoiceError(Exception):
    pass


class STTProvider:
    """Speech-to-text. Implementations: Groq (cheap, fast), Whisper
    local, etc. The skeleton raises so a missing provider fails loudly
    rather than being silently bypassed."""

    name = "abstract"

    async def transcribe(self, audio: bytes,
                         sample_rate: int = 16000) -> str:
        raise VoiceError(
            f"STT provider {self.name!r} not implemented; see "
            f"Deployment & providers in the spec")


class TTSProvider:
    """Text-to-speech. Implementations: ElevenLabs (quality leader),
    Groq/Orpheus (fast/cheap fallback). Same swappable-config pattern
    as the LLM chain in `thrive/llm.py`."""

    name = "abstract"

    async def synthesize(self, text: str) -> bytes:
        raise VoiceError(
            f"TTS provider {self.name!r} not implemented; see "
            f"Deployment & providers in the spec")


class GroqSTT(STTProvider):
    name = "groq"

    def __init__(self, api_key: str, model: str = "whisper-large-v3"):
        self.api_key = api_key
        self.model = model

    async def transcribe(self, audio: bytes,
                         sample_rate: int = 16000) -> str:
        # Wiring point: post multipart to Groq's OpenAI-compatible
        # /audio/transcriptions endpoint. Intentionally not implemented
        # until the text loop ships — see spec §13.
        raise VoiceError("GroqSTT.transcribe is a skeleton; wire when "
                         "the text loop is proven")


class ElevenLabsTTS(TTSProvider):
    name = "elevenlabs"

    def __init__(self, api_key: str, voice_id: str = "default"):
        self.api_key = api_key
        self.voice_id = voice_id

    async def synthesize(self, text: str) -> bytes:
        raise VoiceError("ElevenLabsTTS.synthesize is a skeleton; wire "
                         "when the text loop is proven")


class VoiceBridge:
    """Glue the providers into the existing gateway/notify seams.
    Constructed by Services when THRIVE_VOICE_ENABLED=1. While
    disabled, none of this is constructed and the gateway/notify paths
    are unchanged."""

    def __init__(self, stt: STTProvider | None = None,
                 tts: TTSProvider | None = None):
        self.stt = stt
        self.tts = tts

    async def audio_to_inbound(self, audio: bytes,
                               sample_rate: int = 16000) -> str:
        """The ONLY voice -> Thrive path. Returns plain text; the
        caller routes it to Gateway.handle_inbound. No state."""
        if self.stt is None:
            raise VoiceError("no STT provider bound")
        return await self.stt.transcribe(audio, sample_rate)

    async def event_to_audio(self, event: dict) -> bytes | None:
        """The ONLY voice <- Thrive path. Consumes a Notifier event
        (text-only payload) and returns audio bytes. Returns None if
        TTS is disabled or the event has no speakable text."""
        if self.tts is None:
            return None
        text = event.get("text") or event.get("summary") or ""
        if not text:
            return None
        return await self.tts.synthesize(text[:2000])

    async def stream_events(self) -> AsyncIterator[dict]:
        """Optional: a coroutine that yields Notifier-shaped events for
        a long-lived TTS consumer. Not implemented in the skeleton —
        the relay_cli polling pattern is the proven path until voice
        is committed to."""
        if False:                                # pragma: no cover
            yield {}
        return
