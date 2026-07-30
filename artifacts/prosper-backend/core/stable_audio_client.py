"""
core/stable_audio_client.py — Stable Audio (Stability AI) Client
=================================================================
Generates AI music and sound effects via Stability AI's audio API.
Used as the primary music source in the game asset pipeline — produces
actual composed audio (not library search) tailored to genre and mood.

API ref: https://platform.stability.ai/docs/api-reference#tag/Generate/paths/~1v2beta~1audio~1stable-audio~1generate/post

Env vars required:
  STABLE_AUDIO_API_KEY — Stability AI API key (get at platform.stability.ai)
"""
from __future__ import annotations
import asyncio, base64, os
from pathlib import Path
from typing import Optional

STABLE_AUDIO_KEY = os.getenv("STABLE_AUDIO_API_KEY", "")
STABLE_AUDIO_URL = "https://api.stability.ai/v2beta/audio/stable-audio/generate"


async def generate_audio(
    prompt: str,
    duration_s: float = 90.0,
    output_format: str = "mp3",
    negative_prompt: str = "",
    cfg_scale: float = 7.0,
) -> Optional[bytes]:
    """
    Generate audio from a text prompt via Stability AI Stable Audio.
    Returns raw audio bytes (mp3 or wav), or None on failure.

    Args:
        prompt:          Describe the audio. E.g. "upbeat 8-bit platformer music loop, chiptune"
        duration_s:      Length in seconds (max 180 for Stable Audio)
        output_format:   "mp3" or "wav"
        negative_prompt: What to avoid in the generated audio
        cfg_scale:       Prompt adherence strength (1–10, default 7)
    """
    if not STABLE_AUDIO_KEY:
        return None
    try:
        import httpx
    except ImportError:
        return None

    # Stable Audio uses multipart/form-data
    data: dict = {
        "prompt":          (None, prompt),
        "output_format":   (None, output_format),
        "seconds_total":   (None, str(min(duration_s, 180))),
        "cfg_scale":       (None, str(cfg_scale)),
    }
    if negative_prompt:
        data["negative_prompt"] = (None, negative_prompt)

    headers = {
        "Authorization": f"Bearer {STABLE_AUDIO_KEY}",
        "Accept":        "application/*",
    }

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            r = await client.post(STABLE_AUDIO_URL, files=data, headers=headers)
            r.raise_for_status()

            # API returns JSON with base64 audio OR raw audio bytes
            content_type = r.headers.get("content-type", "")
            if "json" in content_type:
                payload = r.json()
                # {"artifacts": [{"base64": "...", "finishReason": "SUCCESS"}]}
                artifacts = payload.get("artifacts") or [payload]
                b64 = artifacts[0].get("base64", "")
                if b64:
                    return base64.b64decode(b64)
                return None
            else:
                # Raw audio bytes returned directly
                return r.content if r.content else None

    except Exception:
        return None


# ── Genre-tuned prompt presets ────────────────────────────────────────────────

GENRE_MUSIC_PROMPTS: dict = {
    "platformer":     "cheerful upbeat platformer game music loop, 8-bit chiptune with melodic lead, positive and bouncy, no vocals, seamless loop",
    "shooter":        "intense action electronic game music, fast tempo, electronic synths, sci-fi atmosphere, driving beat, no vocals",
    "rpg":            "epic fantasy RPG orchestral music, strings and brass, adventurous mood, loopable, no vocals",
    "survival":       "ambient atmospheric survival game music, tense underscore, nature sounds woven in, minor key, no vocals",
    "horror":         "dark unsettling horror game ambient music, eerie strings, dissonant tones, suspenseful, no vocals",
    "puzzle":         "calm relaxing puzzle game background music, gentle piano and soft synths, thoughtful mood, no vocals",
    "tower_defense":  "epic strategic battle music, dramatic orchestral, building tension, no vocals",
    "racing":         "fast paced racing game music, electronic EDM, high energy, driving beat, adrenaline, no vocals",
    "battle_royale":  "intense battle royale game music, urgent drums, electronic, cinematic tension, no vocals",
    "card":           "mystical card game music, medieval tavern feel, lutes and harps, loopable, no vocals",
    "stealth":        "tense spy thriller game music, jazz-influenced, muted trumpet, bass groove, suspenseful, no vocals",
    "sports":         "upbeat sports arena music, crowd energy, brass fanfare, pumping beat, no vocals",
    "sandbox":        "relaxed exploration game music, acoustic guitar, peaceful and adventurous, no vocals",
    "idle":           "relaxing idle game ambient music, gentle loop, soft piano, satisfying and calm, no vocals",
    "simulator":      "lighthearted fun cartoon game music, bouncy, playful, orchestral comedy style, no vocals",
}

GENRE_SFX_PROMPTS: dict = {
    "platformer": [
        ("jump",          "short bouncy jump sound effect, cartoon, spring boing, 0.5 seconds"),
        ("coin_pickup",   "bright coin collection sound, ding sparkle, rewarding, 0.4 seconds"),
        ("player_death",  "sad trombone losing sound, game over effect, 1 second"),
        ("checkpoint",    "triumphant checkpoint saved sound, positive chime, 1 second"),
    ],
    "shooter": [
        ("laser_fire",    "laser gun shot sound, sci-fi pew, 0.3 seconds"),
        ("explosion",     "medium explosion sound effect, boom, debris, 1.5 seconds"),
        ("player_death",  "dramatic spaceship explosion, game over, 2 seconds"),
        ("powerup",       "power-up collection sound, electronic shimmer, 0.8 seconds"),
    ],
    "rpg": [
        ("sword_swing",   "sword slash whoosh sound effect, metallic, 0.5 seconds"),
        ("magic_spell",   "magic spell cast sound, mystical shimmer, arcane, 1 second"),
        ("level_up",      "triumphant level up fanfare, positive, rewarding, 2 seconds"),
        ("chest_open",    "treasure chest opening sound, creak and sparkle, 1.5 seconds"),
    ],
    "horror": [
        ("monster_groan", "deep horrifying monster groan sound, scary, 2 seconds"),
        ("door_creak",    "old wooden door creaking open, horror, 1.5 seconds"),
        ("heartbeat",     "intense heartbeat sound, tension, fear, 3 seconds loop"),
        ("jumpscare",     "horror jumpscare stinger, loud sharp sound, 0.5 seconds"),
    ],
    "racing": [
        ("engine_rev",    "racing car engine revving sound, high RPM, 2 seconds"),
        ("tire_screech",  "tire screeching around corner, racing game, 1 second"),
        ("boost",         "speed boost activation sound, whoosh acceleration, 1 second"),
        ("collision",     "car crash impact sound, metal crunch, 1.5 seconds"),
    ],
    "survival": [
        ("chop_wood",     "axe chopping wood sound effect, chop thud, 0.8 seconds"),
        ("item_pickup",   "item pickup rustle sound, foley, 0.4 seconds"),
        ("fire_crackle",  "campfire crackling sound, warm, 3 seconds loop"),
        ("animal_threat", "dangerous animal growl nearby, tension, 1.5 seconds"),
    ],
    "tower_defense": [
        ("arrow_fire",    "arrow firing from bow sound, whoosh, 0.5 seconds"),
        ("cannon_fire",   "cannon boom sound effect, deep, powerful, 1.5 seconds"),
        ("enemy_death",   "enemy defeat sound, squish or burst, 0.5 seconds"),
        ("wave_start",    "battle wave start horn fanfare, dramatic, 2 seconds"),
    ],
    "puzzle": [
        ("tile_match",    "puzzle tile match success sound, satisfying pop, 0.4 seconds"),
        ("tile_slide",    "puzzle piece sliding sound, smooth click, 0.3 seconds"),
        ("level_complete","puzzle level complete sound, cheerful short melody, 2 seconds"),
        ("wrong_move",    "wrong move error sound, soft buzz, 0.4 seconds"),
    ],
}

def get_music_prompt(genre: str, title: str = "") -> str:
    base = GENRE_MUSIC_PROMPTS.get(genre, "upbeat game music loop, no vocals, seamless")
    if title:
        return f"{base} — for game titled '{title}'"
    return base

def get_sfx_list(genre: str) -> list:
    return GENRE_SFX_PROMPTS.get(genre, [
        ("click",  "UI button click sound, clean, 0.2 seconds"),
        ("pickup", "item pickup sound, positive, 0.4 seconds"),
    ])
