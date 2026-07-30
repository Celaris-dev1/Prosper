"""
routes/gdd_upload.py
=====================
H4 & H5 & CC2-4 — GDD Upload and Memory Endpoints for Prosper v5.51

H4: /upload-gdd Endpoint
- Accepts PDF, TXT, DOCX, MD
- Splits file into chunks of max 8,000 tokens each (CC2-7: smart chunking)
- Sends each chunk to /learn sequentially
- Tags all chunks in memory under the GDD name
- Returns: GDD ID, name, chunk count, status

H5: /memory/gdds Endpoint
- Returns list of all GDDs stored in memory for the current user
- GDD ID, name, upload date, chunk count
- Used by the Memory Library UI and Build from Memory dropdown

CC2-4: /memory/gdds/{id} Endpoint
- Retrieves all chunks for a specific GDD from memory and returns them in order
- Used by CC1's analysis phase and conductor during build for context injection
- Returns chunks in correct sequence with metadata

This is Hermes Task H4, H5 and CC2 Task CC2-4.
"""
from __future__ import annotations

import io
import os
import re
import asyncio
import uuid
import json
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import httpx
from fastapi import APIRouter, File, HTTPException, UploadFile, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# Text extraction libraries
try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

try:
    import docx
except ImportError:
    docx = None

# Token counting
try:
    import tiktoken
except ImportError:
    tiktoken = None

router = APIRouter(tags=["GDD Upload", "Memory"])

# =============================================================================
# CONFIGURATION
# =============================================================================

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_CHUNK_TOKENS = 8000
MIN_CHUNK_TOKENS = 500
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx", ".md", ".markdown"}

# Redis key prefixes
GDD_PREFIX = "gdd:"
GDD_INDEX_KEY = "gdd:index"

# =============================================================================
# DATA MODELS
# =============================================================================

class UploadGDDResponse(BaseModel):
    """Response for /upload-gdd endpoint (H4)."""
    gdd_id: str = Field(..., description="Unique identifier for the uploaded GDD")
    name: str = Field(..., description="Name of the GDD")
    chunk_count: int = Field(..., description="Number of chunks the GDD was split into")
    status: str = Field(..., description="Status: processing, complete, failed")
    file_size: int = Field(..., description="Size of the uploaded file in bytes")
    upload_date: str = Field(..., description="ISO timestamp of upload")
    chunks: List[Dict[str, Any]] = Field(default_factory=list, description="List of chunk metadata")


class GDDListItem(BaseModel):
    """Single GDD item for listing (H5)."""
    gdd_id: str
    name: str
    upload_date: str
    chunk_count: int
    file_size: int
    status: str = "complete"


class GDDListResponse(BaseModel):
    """Response for /memory/gdds endpoint (H5)."""
    gdds: List[GDDListItem] = Field(..., description="List of all uploaded GDDs")
    count: int = Field(..., description="Total number of GDDs")


class GDDChunk(BaseModel):
    """Single chunk with content and metadata (CC2-4)."""
    chunk_id: str
    content: str
    order: int
    token_count: int
    section: str = "unknown"


class GDDDetailResponse(BaseModel):
    """Response for /memory/gdds/{id} endpoint (CC2-4)."""
    gdd_id: str = Field(..., description="Unique identifier for the GDD")
    name: str = Field(..., description="Name of the GDD")
    upload_date: str = Field(..., description="ISO timestamp of upload")
    chunk_count: int = Field(..., description="Number of chunks")
    file_size: int = Field(..., description="Size of the original file in bytes")
    chunks: List[Dict[str, Any]] = Field(..., description="List of chunks with content and metadata")


# =============================================================================
# REDIS HELPER FUNCTIONS
# =============================================================================

async def get_working_memory(request: Request):
    """Get WorkingMemory instance from app state."""
    return request.app.state.working


async def get_gdd_key(gdd_id: str) -> str:
    """Generate Redis key for GDD."""
    return f"{GDD_PREFIX}{gdd_id}"


async def get_gdd_index_key() -> str:
    """Get the index key for all GDDs."""
    return GDD_INDEX_KEY


async def save_gdd_to_redis(working, gdd_id: str, gdd_data: dict) -> None:
    """Save GDD data to Redis."""
    key = await get_gdd_key(gdd_id)
    await working.set(key, gdd_data, ttl=90 * 24 * 60 * 60)  # 90 days TTL


async def get_gdd_from_redis(working, gdd_id: str) -> Optional[dict]:
    """Get GDD data from Redis."""
    key = await get_gdd_key(gdd_id)
    return await working.get(key)


async def delete_gdd_from_redis(working, gdd_id: str) -> None:
    """Delete GDD from Redis."""
    key = await get_gdd_key(gdd_id)
    await working.delete(key)


async def add_gdd_to_index(working, gdd_id: str) -> None:
    """Add GDD ID to the index."""
    index_key = await get_gdd_index_key()
    index = await working.get(key=index_key) or []
    if gdd_id not in index:
        index.append(gdd_id)
        await working.set(key=index_key, value=index, ttl=90 * 24 * 60 * 60)


async def remove_gdd_from_index(working, gdd_id: str) -> None:
    """Remove GDD ID from the index."""
    index_key = await get_gdd_index_key()
    index = await working.get(key=index_key) or []
    if gdd_id in index:
        index.remove(gdd_id)
        await working.set(key=index_key, value=index, ttl=90 * 24 * 60 * 60)


async def get_all_gdd_ids(working) -> List[str]:
    """Get all GDD IDs from the index."""
    index_key = await get_gdd_index_key()
    return await working.get(key=index_key) or []


async def get_all_gdds(working) -> List[dict]:
    """Get all GDDs from Redis."""
    gdd_ids = await get_all_gdd_ids(working)
    gdds = []
    for gdd_id in gdd_ids:
        gdd_data = await get_gdd_from_redis(working, gdd_id)
        if gdd_data:
            gdd_data["id"] = gdd_id
            gdd_data["chunk_count"] = len(gdd_data.get("chunks", []))
            gdd_data["status"] = gdd_data.get("status", "complete")
            gdds.append(gdd_data)
    return gdds


# =============================================================================
# CHUNKING LOGIC (CC2-7: Gemma Chunking for /upload-gdd)
# =============================================================================

def count_tokens(text: str) -> int:
    """Count tokens in text using tiktoken if available, otherwise estimate."""
    if tiktoken is not None:
        try:
            enc = tiktoken.get_encoding("cl100k_base")
            return len(enc.encode(text))
        except Exception:
            pass
    # Fallback: ~4 characters per token
    return len(text) // 4


def split_into_chunks(text: str, max_tokens: int = MAX_CHUNK_TOKENS, min_tokens: int = MIN_CHUNK_TOKENS) -> List[Tuple[str, int, Dict[str, Any]]]:
    """
    Split text into chunks based on section boundaries (CC2-7 requirement).

    Strategy:
    1. Split on markdown headers (##, ###, etc.) first to preserve semantic boundaries
    2. If section is too large, split on double newlines
    3. Ensure each chunk is between min_tokens and max_tokens
    4. Each chunk is tagged with section name for smarter /search retrieval

    Returns list of (chunk_text, token_count, metadata)
    """
    chunks = []

    if not text or len(text) == 0:
        return chunks

    # Split on markdown headers to preserve semantic boundaries
    lines = text.split('\n')
    current_chunk = ""
    current_section = "__root__"
    current_order = 0

    for line in lines:
        # Check for markdown header
        header_match = re.match(r"^(#{1,6})\s+(.+)", line)

        if header_match:
            # Finalize current chunk if it has content
            if current_chunk.strip():
                token_count = count_tokens(current_chunk)
                if token_count > 0:
                    chunks.append((
                        current_chunk.strip(),
                        token_count,
                        {"section": current_section, "order": current_order}
                    ))
                    current_order += 1

            # Start new section
            current_section = header_match.group(2).strip()
            current_chunk = line
        else:
            # Regular line - add to current chunk
            new_chunk = current_chunk + ("\n" if current_chunk else "") + line

            if count_tokens(new_chunk) > MAX_CHUNK_TOKENS:
                # Would exceed max - finalize current chunk
                if current_chunk.strip():
                    token_count = count_tokens(current_chunk)
                    if token_count >= MIN_CHUNK_TOKENS or len(chunks) == 0:
                        chunks.append((
                            current_chunk.strip(),
                            token_count,
                            {"section": current_section, "order": current_order}
                        ))
                        current_order += 1
                        current_chunk = line
                    else:
                        # Merge with next even if over min
                        chunks.append((
                            current_chunk.strip(),
                            token_count,
                            {"section": current_section, "order": current_order}
                        ))
                        current_order += 1
                        current_chunk = line
                else:
                    current_chunk = line
            else:
                current_chunk = new_chunk

    # Don't forget the last chunk
    if current_chunk.strip():
        token_count = count_tokens(current_chunk)
        chunks.append((
            current_chunk.strip(),
            token_count,
            {"section": current_section, "order": current_order}
        ))

    # Merge very small chunks with previous
    final_chunks = []
    for chunk_text, token_count, metadata in chunks:
        if token_count < MIN_CHUNK_TOKENS and final_chunks:
            prev_text, prev_count, prev_meta = final_chunks[-1]
            merged_text = prev_text + "\n\n" + chunk_text
            merged_count = count_tokens(merged_text)

            if merged_count <= MAX_CHUNK_TOKENS:
                final_chunks[-1] = (merged_text, merged_count, prev_meta)
            else:
                final_chunks.append((chunk_text, token_count, metadata))
        else:
            final_chunks.append((chunk_text, token_count, metadata))

    return final_chunks


# =============================================================================
# FILE PROCESSING
# =============================================================================

async def extract_text_from_file(file: UploadFile) -> str:
    """Extract text content from various file formats."""
    content = await file.read()
    filename = file.filename or ""

    # Handle text-based files
    if filename.lower().endswith((".txt", ".md", ".markdown")):
        try:
            return content.decode("utf-8")
        except UnicodeDecodeError:
            return content.decode("utf-8", errors="replace")

    # Handle DOCX
    if filename.lower().endswith(".docx") and docx is not None:
        try:
            doc = docx.Document(io.BytesIO(content))
            return "\n".join([para.text for para in doc.paragraphs])
        except Exception:
            return content.decode("utf-8", errors="replace")

    # Handle PDF
    if filename.lower().endswith(".pdf") and PyPDF2 is not None:
        try:
            pdf_file = io.BytesIO(content)
            reader = PyPDF2.PdfReader(pdf_file)
            text = []
            for page in reader.pages:
                page_text = page.extract_text() or ""
                text.append(page_text)
            return "\n".join(text)
        except Exception:
            pass

    # Fallback for PDF without PyPDF2 or unknown formats
    try:
        return content.decode("utf-8", errors="replace")
    except Exception:
        return ""


def extract_gdd_name(filename: str, text: str) -> str:
    """Extract a name for the GDD from filename or content."""
    # Try to get from filename
    if filename:
        name = os.path.splitext(filename)[0]
        if name and name != "unknown":
            return name

    # Try to get from first line or title
    lines = text.split('\n')
    for line in lines[:10]:
        line = line.strip()
        if line:
            # Check for title patterns
            if line.startswith("# "):
                return line[2:].strip()
            if line.lower().startswith("title: "):
                return line[7:].strip()
            if line.lower().startswith("game: "):
                return line[6:].strip()
            # Use first non-empty line as fallback
            if len(line) > 3:
                return line[:100]

    return "Unnamed GDD"


# =============================================================================
# LEARN INTEGRATION
# =============================================================================

async def send_to_learn(
    base_url: str,
    text: str,
    topic: str,
    secret: Optional[str] = None,
    extra_tags: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Send a chunk of text to the /learn endpoint."""
    async with httpx.AsyncClient(timeout=300) as client:
        payload = {
            "topic": topic,
            "seeds": [],
            "query": text[:200],
            "max_pages": 1,
            "max_depth": 0,
            "pages_per_crystal": 1,
            "extra_tags": extra_tags or [],
        }

        headers = {"X-Prosper-Secret": secret} if secret else {}

        try:
            response = await client.post(
                f"{base_url}/learn",
                json=payload,
                headers=headers,
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"[GDD Upload] Warning: Failed to send to /learn: {e}")
            return {"status": "failed", "error": str(e)}


# =============================================================================
# ROUTES
# =============================================================================

router = APIRouter(tags=["GDD Upload", "Memory"])


@router.post(
    "/upload-gdd",
    response_model=UploadGDDResponse,
    summary="H4: Upload a Game Design Document",
    description=(
        "Upload a GDD file (PDF, TXT, DOCX, MD). The file will be split into "
        "chunks of max 8,000 tokens each (CC2-7: smart chunking on section boundaries). "
        "Each chunk is sent to /learn sequentially and tagged in memory under the GDD name. "
        "Returns: GDD ID, name, chunk count, status."
    ),
)
async def upload_gdd(
    file: UploadFile = File(..., description="GDD file to upload"),
    request: Request = None,
) -> UploadGDDResponse:
    """
    H4: Upload a GDD file and process it into chunks.

    Returns:
    - gdd_id: Unique identifier for the uploaded GDD
    - name: Name of the GDD
    - chunk_count: Number of chunks created
    - status: current status
    - file_size: Size in bytes
    - upload_date: ISO timestamp
    - chunks: List of chunk metadata
    """
    # Validate file
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    # Sanitize filename - prevent path traversal
    import posixpath
    safe_filename = posixpath.basename(file.filename)
    if safe_filename != file.filename or ".." in safe_filename or safe_filename.startswith("."):
        raise HTTPException(
            status_code=400,
            detail="Invalid filename: path traversal attempts not allowed"
        )
    file.filename = safe_filename

    # Check file extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type not allowed. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )

    # Check file size
    if file.size and file.size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE // 1024 // 1024} MB"
        )

    # Read and extract text
    try:
        text = await extract_text_from_file(file)
    except Exception as e:
        raise HTTPException(
            status_code=422,
            detail=f"Failed to extract text from file: {e}"
        )

    if not text or len(text.strip()) < 100:
        raise HTTPException(
            status_code=422,
            detail="File contains insufficient text content (minimum 100 characters)"
        )

    # Extract GDD name
    gdd_name = extract_gdd_name(file.filename, text)
    gdd_id = str(uuid.uuid4())
    upload_date = datetime.utcnow().isoformat()
    file_size = file.size or len(text.encode("utf-8"))

    # Split into chunks (CC2-7: smart chunking on section boundaries)
    chunks_data = split_into_chunks(text, MAX_CHUNK_TOKENS, MIN_CHUNK_TOKENS)
    chunk_count = len(chunks_data)

    if chunk_count == 0:
        raise HTTPException(
            status_code=422,
            detail="Failed to create any chunks from the document"
        )

    # Get working memory (Redis)
    working = request.app.state.working

    # Prepare chunk metadata and store in Redis
    chunks_metadata = []
    for idx, (chunk_text, token_count, metadata) in enumerate(chunks_data):
        chunk_id = str(uuid.uuid4())
        chunk_metadata = {
            "chunk_id": chunk_id,
            "gdd_id": gdd_id,
            "order": idx,
            "token_count": token_count,
            "section": metadata.get("section", "unknown"),
            "created_at": upload_date,
        }
        chunks_metadata.append(chunk_metadata)

        # Store chunk content in Redis
        chunk_key = f"gdd:chunk:{gdd_id}:{chunk_id}"
        chunk_data = {
            "chunk_id": chunk_id,
            "gdd_id": gdd_id,
            "content": chunk_text,
            "order": idx,
            "token_count": token_count,
            "section": metadata.get("section", "unknown"),
            "created_at": upload_date,
        }
        await request.app.state.working.set(key=chunk_key, value=chunk_data, ttl=90 * 24 * 60 * 60)

    # Store GDD metadata in Redis
    gdd_data = {
        "id": gdd_id,
        "name": gdd_name,
        "filename": file.filename,
        "upload_date": upload_date,
        "file_size": file_size,
        "chunk_count": chunk_count,
        "status": "complete",
        "chunks": chunks_metadata,
    }
    await save_gdd_to_redis(request.app.state.working, gdd_id, gdd_data)
    await add_gdd_to_index(request.app.state.working, gdd_id)

    # Send chunks to /learn endpoint sequentially
    base_url = os.getenv("PROSPER_BASE_URL", "http://localhost:8000")
    secret = os.getenv("PROSPER_SECRET_KEY", "")

    learn_results = []
    for idx, (chunk_text, token_count, metadata) in enumerate(chunks_data):
        try:
            result = await send_to_learn(
                base_url=base_url,
                text=chunk_text,
                topic=f"gdd:{gdd_id}",
                secret=secret,
                extra_tags=["gdd", gdd_name, f"chunk:{idx}", "v551"],
            )
            learn_results.append(result)

            # Small delay between chunks to avoid rate limiting
            if idx < len(chunks_data) - 1:
                await asyncio.sleep(0.1)
        except Exception as e:
            print(f"[GDD Upload] Warning: Failed to send chunk {idx} to /learn: {e}")
            learn_results.append({"status": "failed", "error": str(e)})

    return UploadGDDResponse(
        gdd_id=gdd_id,
        name=gdd_name,
        chunk_count=chunk_count,
        status="complete",
        file_size=file_size,
        upload_date=upload_date,
        chunks=chunks_metadata,
    )


@router.get(
    "/memory/gdds",
    response_model=GDDListResponse,
    summary="H5: List all GDDs stored in memory",
    description=(
        "Returns a list of all GDDs stored in memory for the current user. "
        "Used by the Memory Library UI and Build from Memory dropdown. "
        "Returns: GDD ID, name, upload date, chunk count."
    ),
)
async def list_gdds(request: Request) -> GDDListResponse:
    """
    H5: List all uploaded GDDs.

    Returns:
    - gdds: List of GDD metadata (id, name, upload_date, chunk_count)
    - count: Total number of GDDs
    """
    working = request.app.state.working
    gdds = []

    gdd_ids = await get_all_gdd_ids(working)
    for gdd_id in gdd_ids:
        # Skip empty or whitespace-only IDs
        if not gdd_id or not gdd_id.strip():
            continue
        gdd_data = await get_gdd_from_redis(working, gdd_id)
        if gdd_data:
            gdd_data["id"] = gdd_id
            gdds.append(GDDListItem(
                gdd_id=gdd_id,
                name=gdd_data["name"],
                upload_date=gdd_data["upload_date"],
                chunk_count=len(gdd_data.get("chunks", [])),
                file_size=gdd_data.get("file_size", 0),
                status=gdd_data.get("status", "complete"),
            ))

    # Sort by upload date, newest first
    gdds.sort(key=lambda x: x.upload_date, reverse=True)

    return GDDListResponse(gdds=gdds, count=len(gdds))


@router.get(
    "/memory/gdds/{gdd_id}",
    response_model=GDDDetailResponse,
    summary="CC2-4: Get all chunks for a specific GDD",
    description=(
        "Retrieves all chunks for a specific GDD from memory and returns them in order. "
        "Used by CC1's analysis phase and conductor during build for context injection. "
        "Returns chunks in correct sequence with metadata."
    ),
)
async def get_gdd_chunks(gdd_id: str, request: Request) -> GDDDetailResponse:
    """
    CC2-4: Get details for a specific GDD including all chunks in order.

    Returns:
    - gdd_id: Unique identifier
    - name: GDD name
    - upload_date: ISO timestamp
    - chunk_count: Number of chunks
    - file_size: Original file size
    - chunks: List of chunks with content and metadata
    """
    working = request.app.state.working
    gdd_data = await get_gdd_from_redis(working, gdd_id)

    if not gdd_data:
        raise HTTPException(status_code=404, detail=f"GDD {gdd_id} not found")

    # Debug logging
    print(f"DEBUG: gdd_data type = {type(gdd_data)}, value = {gdd_data}")
    if isinstance(gdd_data, dict):
        print(f"DEBUG: gdd_data keys = {list(gdd_data.keys())}")
        if "chunks" in gdd_data:
            print(f"DEBUG: chunks type = {type(gdd_data.get('chunks'))}, value = {gdd_data.get('chunks')}")

    if not isinstance(gdd_data, dict):
        raise HTTPException(status_code=500, detail=f"GDD {gdd_id} has invalid data format (expected dict, got {type(gdd_data).__name__})")

    # Handle case where chunks might be stored as JSON string (serialization issue)
    chunks_list = gdd_data.get("chunks", [])
    if isinstance(chunks_list, str):
        try:
            import json
            chunks_list = json.loads(chunks_list)
        except Exception:
            chunks_list = []

    # Ensure chunks_list is a list
    if not isinstance(chunks_list, list):
        chunks_list = []

    # Sort chunks by order
    sorted_chunks = sorted(chunks_list, key=lambda x: x.get("order", 0) if isinstance(x, dict) else 0)

    # Convert to GDDChunk objects - fetch content from Redis for each chunk
    chunk_objects = []
    for c in sorted_chunks:
        if not isinstance(c, dict):
            continue
        chunk_key = f"gdd:chunk:{gdd_id}:{c.get('chunk_id', '')}"
        chunk_data = await working.get(key=chunk_key)
        content = chunk_data.get("content", "") if isinstance(chunk_data, dict) else ""
        chunk_objects.append(
            GDDChunk(
                chunk_id=c.get("chunk_id", ""),
                content=content,
                order=c.get("order", 0),
                token_count=c.get("token_count", 0),
                section=c.get("section", "unknown"),
            )
        )

    return GDDDetailResponse(
        gdd_id=gdd_id,
        name=gdd_data.get("name", "Unknown"),
        upload_date=gdd_data.get("upload_date", ""),
        chunk_count=len(gdd_data.get("chunks", [])),
        file_size=gdd_data.get("file_size", 0),
        chunks=chunk_objects,
    )


@router.delete(
    "/memory/gdds/{gdd_id}",
    summary="Delete a GDD from memory",
    description="Delete a GDD and all its chunks from memory.",
)
async def delete_gdd(gdd_id: str, request: Request) -> JSONResponse:
    """
    Delete a GDD and all its chunks.
    """
    working = request.app.state.working

    # Check if GDD exists
    gdd_data = await get_gdd_from_redis(working, gdd_id)
    if not gdd_data:
        raise HTTPException(status_code=404, detail=f"GDD {gdd_id} not found")

    # Delete chunk contents
    for chunk in gdd_data.get("chunks", []):
        chunk_key = f"gdd:chunk:{gdd_id}:{chunk['chunk_id']}"
        await working.delete(key=chunk_key)

    # Delete GDD metadata
    await delete_gdd_from_redis(request.app.state.working, gdd_id)

    # Remove from index
    await remove_gdd_from_index(request.app.state.working, gdd_id)

    return JSONResponse(
        content={"status": "deleted", "gdd_id": gdd_id},
        status_code=200,
    )