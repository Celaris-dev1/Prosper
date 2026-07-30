"""
/files — File upload, analysis, and processing.
Accepts any file type: images, zips, PDFs, text, code, etc.
"""
from __future__ import annotations

import base64
import io
import json
import os
import zipfile
import tempfile
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from pydantic import BaseModel
import httpx

router = APIRouter()

UPLOAD_DIR = os.getenv("PROSPER_UPLOAD_DIR", "/data/uploads")
Path(UPLOAD_DIR).mkdir(parents=True, exist_ok=True)

# ── File type detection ──────────────────────────────────────
IMAGE_EXTS   = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.svg'}
ARCHIVE_EXTS = {'.zip', '.tar', '.gz', '.7z', '.rar'}
TEXT_EXTS    = {'.txt', '.md', '.py', '.js', '.ts', '.tsx', '.jsx', '.json',
                '.yaml', '.yml', '.toml', '.ini', '.cfg', '.env', '.sh',
                '.html', '.css', '.sql', '.xml', '.csv', '.log'}
DOC_EXTS     = {'.pdf', '.docx', '.doc', '.pptx', '.xlsx'}

def _file_type(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext in IMAGE_EXTS:   return "image"
    if ext in ARCHIVE_EXTS: return "archive"
    if ext in TEXT_EXTS:    return "text"
    if ext in DOC_EXTS:     return "document"
    return "unknown"


# ── Image analysis via Gemini Vision ─────────────────────────
async def _analyze_image(file_bytes: bytes, filename: str, prompt: str = "") -> dict:
    """Send an image to Google Gemini for vision analysis."""
    ext = Path(filename).suffix.lower().replace('.', '')
    mime_map = {
        'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'png': 'image/png',
        'gif': 'image/gif', 'webp': 'image/webp', 'bmp': 'image/bmp',
    }
    mime_type = mime_map.get(ext, 'image/png')
    b64 = base64.b64encode(file_bytes).decode('utf-8')

    api_key = os.getenv("GOOGLE_API_KEY", "")
    if not api_key:
        # Fallback to the LLM router for vision-capable models (Groq Llama 4 Maverick)
        groq_key = os.getenv("GROQ_API_KEY", "").split(",")[0]
        if not groq_key:
            return {"error": "No vision API key configured", "status": "NO_KEY"}
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {groq_key}"},
                json={
                    "model": "meta-llama/llama-4-maverick-17b-128e-instruct",
                    "messages": [{
                        "role": "user",
                        "content": [
                            {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64}"}},
                            {"type": "text", "text": prompt or "Describe this image in detail. What do you see?"},
                        ]
                    }],
                    "max_tokens": 1024,
                }
            )
            resp.raise_for_status()
            data = resp.json()
            return {"analysis": data["choices"][0]["message"]["content"], "provider": "groq", "status": "OK"}

    # Google Gemini path
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            f"https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": "gemini-2.0-flash",
                "messages": [{
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64}"}},
                        {"type": "text", "text": prompt or "Describe this image in detail. What do you see?"},
                    ]
                }],
                "max_tokens": 1024,
            }
        )
        resp.raise_for_status()
        data = resp.json()
        return {"analysis": data["choices"][0]["message"]["content"], "provider": "google", "status": "OK"}


# ── ZIP archive analysis ────────────────────────────────────
async def _analyze_zip(file_bytes: bytes, filename: str) -> dict:
    """Extract and analyze contents of a ZIP file."""
    try:
        buf = io.BytesIO(file_bytes)
        with zipfile.ZipFile(buf) as zf:
            entries = []
            total_size = 0
            for info in zf.infolist():
                entries.append({
                    "name": info.filename,
                    "size": info.file_size,
                    "compressed_size": info.compress_size,
                    "is_dir": info.is_dir(),
                })
                total_size += info.file_size

            # Read text-based files
            text_previews = {}
            for info in zf.infolist():
                if info.is_dir():
                    continue
                ext = Path(info.filename).suffix.lower()
                if ext in TEXT_EXTS and info.file_size < 100_000:  # ≤ 100 KB
                    try:
                        content = zf.read(info.filename).decode('utf-8', errors='replace')
                        text_previews[info.filename] = content[:2000]
                    except Exception:
                        pass

        return {
            "status": "OK",
            "file_count": len(entries),
            "total_size_bytes": total_size,
            "entries": entries,
            "text_previews": text_previews,
        }
    except zipfile.BadZipFile:
        return {"status": "ERROR", "error": "Not a valid ZIP file"}
    except Exception as e:
        return {"status": "ERROR", "error": str(e)}


# ── Text file reading ───────────────────────────────────────
async def _read_text(file_bytes: bytes, filename: str) -> dict:
    """Read and return text file content."""
    try:
        content = file_bytes.decode('utf-8', errors='replace')
        lines = content.split('\n')
        return {
            "status": "OK",
            "filename": filename,
            "size_bytes": len(file_bytes),
            "line_count": len(lines),
            "content": content[:10_000],  # Cap at 10K chars
            "truncated": len(content) > 10_000,
        }
    except Exception as e:
        return {"status": "ERROR", "error": str(e)}


# ══════════════════════════════════════════════════════════════
# ROUTES
# ══════════════════════════════════════════════════════════════

@router.post("/upload", summary="Upload and analyze any file")
async def upload_file(
    file: UploadFile = File(...),
    prompt: str = "",
    analyze: bool = True,
):
    """
    Upload any file. Prosper will:
    - Images → AI vision analysis (Gemini or Groq Llama 4)
    - ZIP archives → extract, list files, preview text
    - Text/code → read and return content
    - Documents → extract text (basic)
    - All files are saved to /data/uploads/
    """
    raw = await file.read()
    ftype = _file_type(file.filename or "unknown")
    result = {
        "file_id": uuid.uuid4().hex[:12],
        "filename": file.filename,
        "size_bytes": len(raw),
        "type": ftype,
        "content_type": file.content_type,
        "saved_path": None,
    }

    # Save to disk
    safe_name = f"{result['file_id']}_{Path(file.filename or 'upload').name}"
    saved = os.path.join(UPLOAD_DIR, safe_name)
    with open(saved, "wb") as f:
        f.write(raw)
    result["saved_path"] = saved

    # Analyze based on type
    if analyze:
        if ftype == "image":
            result["analysis"] = await _analyze_image(raw, file.filename or "image.png", prompt)
        elif ftype == "archive":
            result["analysis"] = await _analyze_zip(raw, file.filename or "archive.zip")
        elif ftype in ("text", "document"):
            result["analysis"] = await _read_text(raw, file.filename or "file.txt")
        else:
            result["analysis"] = {
                "status": "OK",
                "note": f"File type '{ftype}' saved but not analyzed. Supported: images, zips, text, code.",
            }

    return result


@router.post("/upload-multiple", summary="Upload multiple files at once")
async def upload_multiple(
    files: List[UploadFile] = File(...),
    analyze: bool = True,
):
    """Upload multiple files in a single request."""
    results = []
    for f in files:
        raw = await f.read()
        ftype = _file_type(f.filename or "unknown")
        r = {
            "file_id": uuid.uuid4().hex[:12],
            "filename": f.filename,
            "size_bytes": len(raw),
            "type": ftype,
        }
        safe_name = f"{r['file_id']}_{Path(f.filename or 'upload').name}"
        saved = os.path.join(UPLOAD_DIR, safe_name)
        with open(saved, "wb") as fh:
            fh.write(raw)
        r["saved_path"] = saved
        if analyze:
            if ftype == "image":
                r["analysis"] = await _analyze_image(raw, f.filename or "image.png")
            elif ftype == "archive":
                r["analysis"] = await _analyze_zip(raw, f.filename or "archive.zip")
            elif ftype in ("text", "document"):
                r["analysis"] = await _read_text(raw, f.filename or "file.txt")
        results.append(r)
    return {"files": results, "count": len(results)}



@router.post("/upload-folder", summary="Upload an entire folder preserving structure")
async def upload_folder(files: List[UploadFile] = File(...), analyze: bool = True):
    """Upload a folder. Files come with webkitRelativePath preserved."""
    results = []
    for file in files:
        raw = await file.read()
        ftype = _file_type(file.filename or "unknown")
        # Get relative path if available (from webkitRelativePath)
        relative_path = file.filename or ""
        r = {
            "file_id": uuid.uuid4().hex[:12],
            "filename": file.filename,
            "relative_path": relative_path,
            "size_bytes": len(raw),
            "type": ftype,
        }
        safe_name = f"{r['file_id']}_{Path(file.filename or 'upload').name}"
        # Preserve folder structure under uploads
        dest_dir = Path(UPLOAD_DIR) / Path(relative_path).parent
        dest_dir.mkdir(parents=True, exist_ok=True)
        saved = dest_dir / Path(file.filename or 'upload').name
        with open(saved, "wb") as fh:
            fh.write(raw)
        r["saved_path"] = str(saved.relative_to(UPLOAD_DIR))
        if analyze:
            if ftype == "image":
                r["analysis"] = await _analyze_image(raw, file.filename or "image.png")
            elif ftype == "archive":
                r["analysis"] = await _analyze_zip(raw, file.filename or "archive.zip")
            elif ftype in ("text", "document"):
                r["analysis"] = await _read_text(raw, file.filename or "file.txt")
        results.append(r)
    return {"files": results, "count": len(results)}


@router.get("/uploads", summary="List uploaded files")
async def list_uploads():
    """List all files in the upload directory."""
    files = []
    for f in sorted(Path(UPLOAD_DIR).iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
        if f.is_file():
            files.append({
                "name": f.name,
                "size": f.stat().st_size,
                "modified": f.stat().st_mtime,
            })
    return {"count": len(files), "files": files[:100]}


@router.delete("/uploads/{filename}", summary="Delete an uploaded file")
async def delete_upload(filename: str):
    path = Path(UPLOAD_DIR) / filename
    if path.exists():
        path.unlink()
        return {"deleted": filename}
    raise HTTPException(404, "File not found")
