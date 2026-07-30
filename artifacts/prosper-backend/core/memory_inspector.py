"""
core/memory_inspector.py — Prosper Memory Inspector
Captures memory usage for Godot (filesystem scan), Phaser (Chrome DevTools
heap via Puppeteer agent), and Pygame (psutil RSS). Returns a MemorySnapshot
with per-category breakdown, top consumers, and actionable recommendations.
"""
from __future__ import annotations
import asyncio, json, os, struct, time, uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

@dataclass
class MemoryEntry:
    category: str; name: str; size_bytes: int
    path: str = ""; recommendation: str = ""
    @property
    def size_mb(self): return round(self.size_bytes / 1_048_576, 3)

@dataclass
class MemorySnapshot:
    snapshot_id: str = field(default_factory=lambda: uuid.uuid4().hex[:10])
    platform: str = ""; captured_at: float = field(default_factory=time.time)
    total_bytes: int = 0; peak_bytes: int = 0
    entries: List[MemoryEntry] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    raw: Dict[str, Any] = field(default_factory=dict)

    @property
    def total_mb(self): return round(self.total_bytes / 1_048_576, 2)

    def to_dict(self):
        cats: Dict[str,int] = {}
        for e in self.entries: cats[e.category] = cats.get(e.category,0)+e.size_bytes
        top = sorted(self.entries,key=lambda e:e.size_bytes,reverse=True)[:10]
        return {
            "snapshot_id": self.snapshot_id, "platform": self.platform,
            "captured_at": self.captured_at, "total_mb": self.total_mb,
            "peak_bytes": self.peak_bytes, "entry_count": len(self.entries),
            "by_category": {k:round(v/1_048_576,2) for k,v in cats.items()},
            "top_consumers": [{"name":e.name,"category":e.category,"size_mb":e.size_mb,
                               "recommendation":e.recommendation} for e in top],
            "recommendations": self.recommendations,
        }

_TEX={".png",".jpg",".jpeg",".webp",".svg",".bmp",".tga"}
_AUD={".wav",".mp3",".ogg",".flac",".aiff"}
_SCR={".gd",".gdshader",".js",".ts",".py",".lua",".cs"}
_SCN={".tscn",".scn",".tres"}

def _read_png_dims(path):
    try:
        with open(path,"rb") as f:
            if f.read(8)!=b"\x89PNG\r\n\x1a\n": return None
            f.read(4); chunk=f.read(4)
            if chunk!=b"IHDR": return None
            return struct.unpack(">II",f.read(8))
    except: return None

class MemoryInspector:
    def __init__(self, platform="godot+gdscript"): self.platform=platform

    async def capture(self, project_dir="", puppeteer_session_id="") -> MemorySnapshot:
        snap = MemorySnapshot(platform=self.platform)
        if "godot" in self.platform or not self.platform:
            await self._godot(snap, project_dir)
        elif "phaser" in self.platform or "js" in self.platform:
            await self._phaser(snap, puppeteer_session_id)
        elif "pygame" in self.platform:
            await self._godot(snap, project_dir)
            try:
                import psutil; info=psutil.Process().memory_info()
                snap.peak_bytes=info.rss
            except: pass
        else:
            await self._godot(snap, project_dir)
        self._recs(snap); return snap

    async def _godot(self, snap, project_dir):
        root=Path(project_dir)
        if not root.exists():
            snap.recommendations.append("Project dir not found — run build first"); return
        TEX_WARN=int(os.getenv("PROSPER_MAX_TEXTURE_MB","8"))*1_048_576
        AUD_WARN=int(os.getenv("PROSPER_MAX_AUDIO_MB","10"))*1_048_576
        for f in root.rglob("*"):
            if not f.is_file(): continue
            ext=f.suffix.lower(); size=f.stat().st_size; rel=str(f.relative_to(root))
            if ext in _TEX:
                cat="texture"; rec=f"Texture {f.name} is {size/1_048_576:.1f} MB — convert to WebP" if size>TEX_WARN else ""
            elif ext in _AUD: cat="audio"; rec=f"Audio {f.name} {size/1_048_576:.1f} MB — encode OGG" if size>AUD_WARN else ""
            elif ext in _SCR: cat="script"; rec=""
            elif ext in _SCN: cat="scene"; rec=""
            else: cat="misc"; rec=""
            snap.entries.append(MemoryEntry(category=cat,name=f.name,size_bytes=size,path=rel,recommendation=rec))
            snap.total_bytes+=size
        snap.peak_bytes=snap.total_bytes

    async def _phaser(self, snap, session_id):
        url=os.getenv("AGENT_SERVICE_URL","http://localhost:3001")
        try:
            import httpx
            async with httpx.AsyncClient(timeout=30) as c:
                r=await c.post(f"{url}/devtools/heap-snapshot",json={"session_id":session_id})
            if r.status_code==200:
                d=r.json(); snap.total_bytes=d.get("total_size",0); snap.peak_bytes=d.get("peak_size",0)
                for n in d.get("nodes",[]):
                    snap.entries.append(MemoryEntry(category=n.get("type","misc"),name=n.get("name","?"),size_bytes=n.get("self_size",0)))
        except Exception as e: snap.recommendations.append(f"Heap snapshot unavailable: {e}")

    def _recs(self, snap):
        total_mb=snap.total_mb
        if total_mb>256: snap.recommendations.append(f"Total {total_mb:.0f} MB exceeds 256 MB threshold")
        tex=sum(e.size_bytes for e in snap.entries if e.category=="texture")/1_048_576
        if tex>50: snap.recommendations.append(f"Textures {tex:.0f} MB — pack atlases + WebP")
        aud=sum(e.size_bytes for e in snap.entries if e.category=="audio")/1_048_576
        if aud>20: snap.recommendations.append(f"Audio {aud:.0f} MB — normalise -14 LUFS + OGG/Vorbis")
