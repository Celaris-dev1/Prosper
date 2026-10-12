"""A searchable index of every pack Prosper has (built-in and user-added), so a build can look things up instead of starting from nothing.

For each part of a game (a unit) the builder asks: which packs already do something like this? ``reference_block`` scores every pack
against the unit and the game spec, picks the best few, and returns a prompt block that shows their most relevant files as reference
material. Gameplay is never to be copied unless the spec asks for it: the block says so.

    search(query, engine="phaser", k=4)          ranked [(score, doc)]
    reference_block(unit, plan, exclude_ids=...) text for the builder prompt ("" when nothing fits)
    reset_cache()                                call after a pack is added or removed

Environment: PROSPER_CROSS_REFERENCES=0 turns it off; PROSPER_CROSS_REF_BUDGET (characters, default 6000); PROSPER_CROSS_REF_PACKS (default 3).
"""
from __future__ import annotations

import math
import os
import re
import threading
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from . import manifest as mf, registry

_STOP = set("the a an and or of to in on for with from by is are be as at it its this that game games one two three new use used using "
            "src index main js ts json md png jpg html css system systems unit units pack template assets asset core".split())
_TEXT_SUFFIXES = {".js", ".mjs", ".ts", ".json", ".md", ".txt", ".html", ".css", ".yaml", ".yml", ".glsl"}
_ASSET_SUFFIXES = {".glb", ".gltf", ".png", ".jpg", ".jpeg", ".webp", ".ogg", ".mp3", ".wav", ".ttf", ".otf", ".woff", ".woff2", ".obj", ".fbx", ".svg"}
_MAX_FILE_CHARS = 5000
_TTL = 60.0
_LOCK = threading.Lock()
_CACHE: Dict[str, Any] = {"at": 0.0, "docs": []}


def enabled() -> bool:
    return os.getenv("PROSPER_CROSS_REFERENCES", "1") != "0"


def tokens(text: str) -> List[str]:
    """Lowercase words; camelCase and snake_case are split; very short words and filler are dropped."""
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text or "")
    out = []
    for w in re.findall(r"[A-Za-z][A-Za-z0-9]+", text):
        w = w.lower()
        if len(w) < 3 or w in _STOP:
            continue
        out.append(w[:-1] if w.endswith("s") and len(w) > 4 else w)
    return out


@dataclass
class Doc:
    id: str
    kind: str
    engine: str
    family: str
    name: str
    summary: str
    origin: str
    root: Path
    licenses: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    counts: Counter = field(default_factory=Counter)
    files: List[str] = field(default_factory=list)

    @property
    def user(self) -> bool:
        return self.origin == "user"


def _list_files(root: Path, limit: int = 600) -> List[str]:
    out: List[str] = []
    if not root.is_dir():
        return out
    for p in mf.iter_content(root):
        out.append(p.relative_to(root).as_posix())
        if len(out) >= limit:
            break
    return out


def _doc_for(e: registry.Entry) -> Optional[Doc]:
    m = e.manifest
    if m.get("kind") == "service":
        return None
    files = _list_files(e.content)
    lic = list((m.get("license") or {}).get("assets") or [])
    d = Doc(id=m["id"], kind=m.get("kind", ""), engine=m.get("engine", "any"), family=m.get("family", ""), name=m.get("name", ""),
            summary=m.get("summary", ""), origin=e.origin, root=e.content, licenses=lic, tags=list(m.get("tags") or []), files=files)
    bag: Counter = Counter()
    for text, weight in ((m["id"].replace(".", " ").replace("__", " "), 3), (d.name, 3), (d.summary, 2), (d.family.replace(":", " "), 3),
                         (" ".join(d.tags), 4), (" ".join(m.get("provides") or []), 2)):
        for t in tokens(text):
            bag[t] += weight
    for k in m.get("knobs") or []:
        for t in tokens(f"{k.get('name', '')} {k.get('doc', '')}"):
            bag[t] += 1
    for f in files:
        for t in tokens(f):
            bag[t] += 1
    d.counts = bag
    return d


def build_docs() -> List[Doc]:
    docs: List[Doc] = []
    for pid, es in registry.discover().items():
        if pid.startswith("?") or not es:
            continue
        try:
            d = _doc_for(es[0])
        except Exception:
            continue
        if d:
            docs.append(d)
    return docs


def docs() -> List[Doc]:
    with _LOCK:
        if time.time() - _CACHE["at"] > _TTL or not _CACHE["docs"]:
            _CACHE["docs"] = build_docs()
            _CACHE["at"] = time.time()
        return list(_CACHE["docs"])


def reset_cache() -> None:
    with _LOCK:
        _CACHE["at"] = 0.0
        _CACHE["docs"] = []


def _user_off(pool: List[Doc]) -> set:
    """User packs the settings turned off (all of them, or one by one)."""
    if not any(d.user for d in pool):
        return set()
    try:
        from . import user_packs
        st = user_packs.get_settings()
    except Exception:
        return set()
    return {d.id for d in pool if d.user and (not st["use_in_builds"] or d.id in st["disabled"])}


def _engine_ok(doc_engine: str, want: str) -> bool:
    return not want or want == "any" or doc_engine in ("any", want)


def search(query: str, *, engine: str = "", k: int = 4, kinds: Optional[Sequence[str]] = None, exclude_ids: Iterable[str] = (),
           pool: Optional[List[Doc]] = None, min_score: float = 2.0) -> List[Tuple[float, Doc]]:
    """BM25-style keyword ranking of packs against the query. A pack of another engine never matches."""
    pool = docs() if pool is None else pool
    skip = set(exclude_ids) | _user_off(pool)
    cand = [d for d in pool if d.id not in skip and _engine_ok(d.engine, engine) and (not kinds or d.kind in kinds)]
    q = Counter(tokens(query))
    if not q or not cand:
        return []
    n = len(cand)
    df = Counter()
    for d in cand:
        for t in q:
            if d.counts.get(t):
                df[t] += 1
    avg = sum(sum(d.counts.values()) for d in cand) / n or 1.0
    scored: List[Tuple[float, Doc]] = []
    for d in cand:
        dl = sum(d.counts.values()) or 1
        s = 0.0
        for t, qf in q.items():
            tf = d.counts.get(t, 0)
            if not tf:
                continue
            idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
            s += idf * (tf * 2.2) / (tf + 1.2 * (0.25 + 0.75 * dl / avg)) * (1 + 0.2 * min(qf, 3))
        if s <= 0:
            continue
        if d.user:
            s *= 1.15                        # the user added it on purpose
        scored.append((s, d))
    scored.sort(key=lambda x: (-x[0], x[1].id))
    return [x for x in scored if x[0] >= min_score][:k]


# ── showing a pack's files ────────────────────────────────────────────────

def _read(path: Path, limit: int) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")[:limit]
    except OSError:
        return ""


def pick_files(doc: Doc, query_tokens: Sequence[str], max_files: int = 3) -> List[str]:
    """The text files of a pack that look most like the query: file name and folder first, then the start of the content."""
    q = set(query_tokens)
    scored: List[Tuple[float, str]] = []
    for rel in doc.files:
        p = Path(rel)
        if p.suffix.lower() not in _TEXT_SUFFIXES or "downloaded" in rel or rel.endswith(("SKILL.json", "pack.json")):
            continue
        path_hits = len(q & set(tokens(rel)))
        full = doc.root / rel
        try:
            if full.stat().st_size > 120_000:
                continue
        except OSError:
            continue
        body = Counter(tokens(_read(full, 4000)))
        body_hits = sum(1 for t in q if body.get(t))
        s = path_hits * 3 + body_hits * 0.5
        if rel in ("SKILL.md", "README.md"):
            s += 1.5
        if s > 0:
            scored.append((s, rel))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [rel for _, rel in scored[:max_files]]


def _asset_summary(doc: Doc, limit: int = 12) -> str:
    names = [Path(f).name for f in doc.files if Path(f).suffix.lower() in _ASSET_SUFFIXES]
    if not names:
        return ""
    extra = f" (+{len(names) - limit} more)" if len(names) > limit else ""
    return "assets available: " + ", ".join(names[:limit]) + extra


def _g(obj: Any, *names: str, default: str = "") -> str:
    for n in names:
        v = getattr(obj, n, None)
        if v:
            return str(v)
    return default


def query_for(unit: Any, plan: Any) -> str:
    spec = getattr(plan, "spec", None)
    parts = [_g(unit, "id", "name", "title"), _g(unit, "summary", "description", "purpose"), _g(unit, "genre"),
             _g(spec, "title"), _g(spec, "genre"), _g(spec, "description")]
    return " ".join(p for p in parts if p)[:3000]


def reference_block(unit: Any, plan: Any, *, exclude_ids: Iterable[str] = (), budget: Optional[int] = None, k: Optional[int] = None,
                    pool: Optional[List[Doc]] = None) -> str:
    """Prompt text with the best-matching packs' relevant files. Empty when disabled or nothing fits."""
    if not enabled():
        return ""
    try:
        budget = budget if budget is not None else int(os.getenv("PROSPER_CROSS_REF_BUDGET", "6000"))
        k = k if k is not None else int(os.getenv("PROSPER_CROSS_REF_PACKS", "3"))
        spec = getattr(plan, "spec", None)
        engine = (_g(unit, "platform") or _g(spec, "platform")).lower()
        if "three" in engine or engine in ("web3d", "3d"):
            engine = "threejs"
        query = query_for(unit, plan)
        hits = search(query, engine=engine, k=k * 3, exclude_ids=exclude_ids, pool=pool)
        seen, uniq = set(), []
        for score, d in hits:                              # small/medium/large of one family say the same thing: keep the best
            key = (d.engine, d.family, d.kind) if d.kind == "template" and d.family else (d.id,)
            if key not in seen:
                seen.add(key)
                uniq.append((score, d))
        hits = uniq[:k]
        if not hits:
            return ""
        qt = tokens(query)
        head = ("\n\n**REFERENCE PACKS — proven code and assets that resemble this part.** Look at how they solve the same kind of job "
                "(structure, APIs, wiring, naming). They are examples, not a base: do NOT copy their gameplay, rules, levels or art style "
                "unless THIS spec asks for them, and keep every file consistent with this build's own contracts.")
        parts = [head]
        used = len(head)
        for score, d in hits:
            if used >= budget:
                break
            who = "USER PACK" if d.user else "built-in"
            lic = f" · licence {', '.join(d.licenses)}" if d.licenses else ""
            title = f"\n\n### {d.name or d.id} ({d.kind}, {who}{lic})\n{d.summary}".rstrip()
            block = [title]
            if d.kind == "asset":
                a = _asset_summary(d)
                if a:
                    block.append(a)
            for rel in pick_files(d, qt):
                room = min(_MAX_FILE_CHARS, budget - used - sum(len(x) for x in block))
                if room < 400:
                    break
                body = _read(d.root / rel, room)
                if body.strip():
                    block.append(f"--- `{d.id}:{rel}` ---\n```\n{body}\n```")
            text = "\n".join(block)
            if len(block) > 1 or d.kind == "asset":
                parts.append(text)
                used += len(text)
        return "\n".join(parts) if len(parts) > 1 else ""
    except Exception as e:
        print(f"[references] skipped (non-blocking): {e}")
        return ""
