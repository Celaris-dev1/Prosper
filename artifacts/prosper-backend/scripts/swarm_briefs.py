#!/usr/bin/env python3
"""Write varied game briefs with an LLM (River, OpenAI-compatible) as swarm specs. Replaces the fill-in-the-blank generators when variety matters.

  RIVER_KEYS=rv_... python scripts/swarm_briefs.py --count 200 --avoid swarm/specs/*.json --out swarm/specs/briefs-001.json

Each call asks for 5 briefs in one VOICE (terse idea, long design doc, beginner with typos, non-English, referenced-game, odd constraint, ...)
for one PLATFORM/GENRE seed. Briefs are deduplicated against every --avoid file and each other (word-shingle Jaccard), then written in the
same format as swarm_specs.py. Deterministic seeds, not deterministic text. Keep the benchmark briefs out of training by passing their files to --avoid.
"""
from __future__ import annotations

import argparse, hashlib, json, os, random, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

BASE, MODEL = "https://api.river.ai/v1", "deepseek-ai/DeepSeek-V4.1-Flash"
VOICES = [
    "a vague one-line idea, 6 to 14 words, no mechanics named (e.g. 'a game where you're a ghost haunting a hotel')",
    "a long design document: 120 to 220 words, numbered mechanics, win and lose conditions, a list of screens",
    "a beginner who is not a programmer: casual wording, a couple of typos, says what they want to feel, not how it works",
    "a brief written in a non-English language (rotate Spanish, Portuguese, German, French, Turkish, Indonesian); keep game terms natural",
    "a brief that names a famous game as a reference and then changes one thing about it",
    "a brief with one odd constraint (one-button controls, no combat, phone-first portrait, ten-second rounds, no text at all, colour-blind friendly)",
    "a pitch for a specific audience (a kid, a commuter, a speedrunner, a puzzle fan, a streamer's viewers) with the mood they want",
    "a feature list: bullet points of 5 to 9 mechanics, no story",
    "a story-first brief: the setting and character in two sentences, then what the player does",
    "a technical designer: names systems (spawner, state machine, economy, save data, difficulty curve) and numbers (speeds, counts, timers)",
]
GENRES_2D = ["platformer", "top-down action", "puzzle", "match-3", "tower defense", "endless runner", "card or deck game", "roguelite", "management or tycoon",
             "rhythm", "turn-based tactics", "shoot-em-up", "physics toy", "visual novel or quiz", "racing", "idle or clicker", "farming or cooking", "sports", "word game", "fighting"]
GENRES_3D = ["third-person stealth", "arena brawler", "racing", "3D platformer", "space flight", "tower defense", "survival", "exploration puzzle", "first-person shooter",
             "city builder", "flight or sailing sim", "horror", "tactical roguelike", "golf or mini-golf", "rail shooter", "dungeon crawler", "sandbox or physics", "stunt driving"]
PROMPT = ("You write game ideas as a real user would type them into an AI game builder. Platform: {plat}. Genre seed: {genre}. Voice: {voice}.\n"
          "Write {n} DIFFERENT briefs in that voice. Each must describe a different game, with a different setting and a different core twist. "
          "Do not number them, do not explain. Output one JSON array of {n} strings and nothing else.")


def ask(key: str, plat: str, genre: str, voice: str, n: int) -> list[str]:
    body = {"model": MODEL, "temperature": 1.0, "max_tokens": 3500,
            "messages": [{"role": "user", "content": PROMPT.format(plat=plat, genre=genre, voice=voice, n=n)}]}
    for attempt in range(3):
        try:
            r = httpx.post(BASE + "/chat/completions", headers={"Authorization": "Bearer " + key}, json=body, timeout=120)
            r.raise_for_status()
            t = r.json()["choices"][0]["message"]["content"]
            m = re.search(r"\[.*\]", t, re.S)
            arr = json.loads(m.group(0)) if m else []
            return [s.strip() for s in arr if isinstance(s, str) and 15 <= len(s.strip()) <= 3000]
        except Exception:
            time.sleep(2 + attempt * 3)
    return []


def shingles(s: str) -> set:
    w = re.findall(r"\w+", s.lower())
    return {" ".join(w[i:i + 3]) for i in range(max(1, len(w) - 2))}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=200)
    ap.add_argument("--threejs-share", type=float, default=0.5)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--start", type=int, default=1000, help="first title number")
    ap.add_argument("--avoid", nargs="*", default=[])
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    keys = [k for k in re.split(r"[,\s]+", os.getenv("RIVER_KEYS", "")) if k]
    if not keys:
        sys.exit("set RIVER_KEYS")
    seen = [shingles(s.get("description", "")) for f in a.avoid for s in json.loads(Path(f).read_text())]
    rng = random.Random(a.seed)
    jobs = []
    for i in range(-(-a.count * 13 // 10 // 5)):             # 30% extra calls to cover duplicates and drops
        d3 = rng.random() < a.threejs_share
        jobs.append((keys[i % len(keys)], "three.js 3D" if d3 else "Phaser 2D", rng.choice(GENRES_3D if d3 else GENRES_2D), VOICES[i % len(VOICES)], d3))
    out, dropped = [], 0
    with ThreadPoolExecutor(a.workers) as ex:
        for (_, plat, genre, voice, d3), briefs in zip(jobs, ex.map(lambda j: ask(j[0], j[1], j[2], j[3], 5), jobs)):
            for b in briefs:
                sh = shingles(b)
                if any(len(sh & o) / max(1, len(sh | o)) > 0.5 for o in seen):
                    dropped += 1
                    continue
                seen.append(sh)
                out.append({"title": f"Brief {a.start + len(out):04d} {genre.title()}", "description": b, "platform": "threejs" if d3 else "phaser",
                            "genre": genre, "_family": "brief:" + voice.split(" ")[1].strip(",:"), "_size": "medium", "_voice": voice[:40]})
            if len(out) >= a.count:
                break
    out = out[:a.count]
    Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(len(out), "briefs ->", a.out, "| dropped as near-duplicates:", dropped)


if __name__ == "__main__":
    main()
