"""
core/asset_validator.py — Post-generation asset validation
Checks textures (size, dims, PNG header), audio (size, format), scripts
(UTF-8, empty, Godot-3 patterns), and 3D models (size). Returns
ValidationResult with severity-tagged issues and suggested fixes.
"""
from __future__ import annotations
import os,re,struct
from dataclasses import dataclass,field
from pathlib import Path
from typing import Any,Dict,List,Optional

@dataclass
class ValidationIssue:
    severity:str; file:str; code:str; message:str; fix:str=""
    def to_dict(self): return {"severity":self.severity,"file":self.file,"code":self.code,"message":self.message,"fix":self.fix}

@dataclass
class ValidationResult:
    issues:List[ValidationIssue]=field(default_factory=list); files_checked:int=0
    @property
    def errors(self): return [i for i in self.issues if i.severity=="error"]
    @property
    def warnings(self): return [i for i in self.issues if i.severity=="warning"]
    @property
    def passed(self): return not self.errors
    def to_dict(self): return {"passed":self.passed,"files_checked":self.files_checked,
        "error_count":len(self.errors),"warning_count":len(self.warnings),
        "issues":[i.to_dict() for i in self.issues]}

_MAX_TEX=int(os.getenv("PROSPER_MAX_TEXTURE_MB","8"))*1_048_576
_MAX_AUD=int(os.getenv("PROSPER_MAX_AUDIO_MB","10"))*1_048_576
_MAX_MDL=int(os.getenv("PROSPER_MAX_MODEL_MB","50"))*1_048_576
_MAX_DIM=int(os.getenv("PROSPER_MAX_TEXTURE_DIM","4096"))

def _png_dims(path):
    try:
        with open(path,"rb") as f:
            if f.read(8)!=b"\x89PNG\r\n\x1a\n": return None
            f.read(4)
            if f.read(4)!=b"IHDR": return None
            return struct.unpack(">II",f.read(8))
    except: return None

_TEX={".png",".jpg",".jpeg",".webp",".bmp",".tga"}
_AUD={".wav",".mp3",".ogg",".flac"}
_SCR={".gd",".gdshader",".js",".ts",".py",".lua",".cs"}
_MDL={".glb",".gltf",".fbx",".obj",".dae"}

def _vtex(path,rel):
    out=[]; size=os.path.getsize(path)
    if size>_MAX_TEX: out.append(ValidationIssue("warning",rel,"TEX_SIZE",
        f"Texture {size/1_048_576:.1f} MB exceeds limit","Convert to WebP: cwebp -q 80 in.png -o out.webp"))
    if path.lower().endswith(".png"):
        dims=_png_dims(path)
        if dims:
            w,h=dims
            if w>_MAX_DIM or h>_MAX_DIM: out.append(ValidationIssue("warning",rel,"TEX_DIM",
                f"Dimensions {w}×{h} exceed {_MAX_DIM}px",f"Resize: convert -resize {_MAX_DIM}x{_MAX_DIM}\\> in.png out.png"))
            if w==0 or h==0: out.append(ValidationIssue("error",rel,"TEX_CORRUPT","PNG reports zero dimension","Re-export the texture"))
    return out

def _vaud(path,rel):
    out=[]; size=os.path.getsize(path)
    if size>_MAX_AUD: out.append(ValidationIssue("warning",rel,"AUD_SIZE",
        f"Audio {size/1_048_576:.1f} MB exceeds limit","ffmpeg -i in.wav -c:a libvorbis -q:a 4 out.ogg"))
    if path.lower().endswith(".wav"): out.append(ValidationIssue("info",rel,"AUD_FORMAT",
        "WAV file — consider OGG for smaller size","ffmpeg -i in.wav -c:a libvorbis -q:a 4 out.ogg"))
    return out

def _vscr(path,rel):
    out=[]
    if os.path.getsize(path)==0:
        return [ValidationIssue("error",rel,"SCRIPT_EMPTY","Script is empty","Re-generate the script")]
    try:
        with open(path,"r",encoding="utf-8") as f: c=f.read()
        if len(c)<10: out.append(ValidationIssue("warning",rel,"SCRIPT_TINY",
            f"Script only {len(c)} chars — may be truncated","Increase LLM max_tokens"))
        if path.endswith(".gd") and "yield(" in c: out.append(ValidationIssue("error",rel,"GD_YIELD",
            "Godot 3 yield() — not valid in Godot 4","Replace with: await signal_name"))
        if path.endswith(".gd") and re.search(r'\.connect\(["\']',c): out.append(ValidationIssue("error",rel,"GD_CONNECT",
            "Godot 3 connect() string syntax","Use: my_signal.connect(_on_handler)"))
        if path.endswith(".gd") and "onready var" in c: out.append(ValidationIssue("error",rel,"GD_ONREADY",
            "Godot 3 onready — use @onready in Godot 4","Replace: onready var x → @onready var x"))
    except UnicodeDecodeError: out.append(ValidationIssue("error",rel,"SCRIPT_ENCODING","Not valid UTF-8","Re-save with UTF-8"))
    return out

import re as _re
def _vmdl(path,rel):
    size=os.path.getsize(path)
    if size>_MAX_MDL: return [ValidationIssue("warning",rel,"MODEL_SIZE",
        f"Model {size/1_048_576:.1f} MB exceeds limit","Decimate in Blender or use Draco compression")]
    return []

def validate_project(project_dir:str)->ValidationResult:
    result=ValidationResult(); root=Path(project_dir)
    if not root.exists():
        result.issues.append(ValidationIssue("error",project_dir,"DIR_NOT_FOUND","Project dir not found","Run build first")); return result
    for f in root.rglob("*"):
        if not f.is_file(): continue
        ext=f.suffix.lower(); rel=str(f.relative_to(root)); result.files_checked+=1
        if ext in _TEX: result.issues.extend(_vtex(str(f),rel))
        elif ext in _AUD: result.issues.extend(_vaud(str(f),rel))
        elif ext in _SCR: result.issues.extend(_vscr(str(f),rel))
        elif ext in _MDL: result.issues.extend(_vmdl(str(f),rel))
    return result
