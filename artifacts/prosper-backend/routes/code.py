"""
Commandment 3 — /code (CODE)
Task Mode: Generate, test, and (optionally) execute code.
"""
import asyncio
import os
import subprocess
import tempfile
import uuid

from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from core.llm import llm_call
from core.project_memory import Project, ProjectFile
from memory.retrieval import MemoryRetriever

router = APIRouter()

WORKSPACE_DIR = os.getenv("PROSPER_WORKSPACE_DIR", "/workspace")

# Code execution is OFF by default. Set PROSPER_ALLOW_CODE_EXEC=true to enable
# /code/run and the run=true flag on /code. Even when enabled, the subprocess
# inherits NO environment variables (no API keys, no secrets) and runs with a
# 30-second wall-clock cap.
def _exec_allowed() -> bool:
    return os.getenv("PROSPER_ALLOW_CODE_EXEC", "false").strip().lower() in ("1", "true", "yes")

CODE_SYSTEM = """You are Prosper's Code Engine in TASK MODE.

You write clean, production-ready code. No placeholders. No TODOs unless explicitly asked.
Always include:
- Proper error handling
- Inline comments for complex logic
- A usage example at the bottom as a comment

Output ONLY the code block. No extra prose unless explaining a design decision."""


class CodeRequest(BaseModel):
    project_id: Optional[str] = None
    task: str
    language: Optional[str] = "python"
    context: Optional[str] = None
    run: Optional[bool] = False
    filename: Optional[str] = None
    read_files: Optional[List[str]] = []
    # Auto-retrieval: when true, /code queries the memory layers for crystals
    # matching `memory_topics` (defaults to [language]) and injects the top
    # `memory_top_k` chunks as additional context. This is what makes Prosper
    # progressively better at a language as /learn pumps more crystals in.
    use_memory: Optional[bool] = True
    memory_topics: Optional[List[str]] = None
    memory_top_k: Optional[int] = 4
    memory_candidate_pool: Optional[int] = 24


class CodeResponse(BaseModel):
    task_id: str
    language: str
    code: str
    filename: Optional[str]
    execution_result: Optional[dict]
    status: str


@router.post("", summary="Generate, test, and optionally run code")
async def code(req: CodeRequest, request: Request):
    sensory = request.app.state.sensory
    task_id = str(uuid.uuid4())[:8]

    context_block = (
        f"\n\n**Context / Existing Code:**\n```\n{req.context}\n```" if req.context else ""
    )

    project_context_str = ""
    if req.project_id:
        project = request.app.state.projects.load_project(req.project_id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        for file_path in req.read_files or []:
            project_file = project.get_file(file_path)
            if project_file:
                project_context_str += (
                    f"\n\n### File: {file_path}\n```\n{project_file.content}\n```\n"
                )
            else:
                print(f"Warning: file {file_path} not found in project {req.project_id}")

    # ── Auto-retrieval: pull learned-knowledge crystals as context ─────
    memory_block = ""
    memory_used: List[dict] = []
    if req.use_memory:
        try:
            memory_block, memory_used = await _retrieve_memory_context(
                request.app.state,
                task=req.task,
                language=req.language or "python",
                topics=req.memory_topics,
                top_k=req.memory_top_k or 4,
                candidate_pool=req.memory_candidate_pool or 24,
            )
        except Exception as e:
            # Memory failure must NEVER block code generation.
            print(f"⚠️  /code memory retrieval skipped: {e}")
            memory_block, memory_used = "", []

    full_prompt = f"""**TASK:** {req.task}
**LANGUAGE:** {req.language}
{memory_block}
{context_block}
{project_context_str}

Write the complete, production-ready code now."""

    generated_code = await llm_call(
        full_prompt,
        system=CODE_SYSTEM,
        mode="task",
        context=sensory.get_conversation(10),
    )

    code_clean = _strip_fences(generated_code, req.language)

    saved_path: Optional[str] = None
    if req.filename:
        if req.project_id:
            project = request.app.state.projects.load_project(req.project_id)
            if not project:
                raise HTTPException(status_code=404, detail="Project not found")
            project_file = ProjectFile(path=req.filename, content=code_clean)
            project.add_file(project_file)
            request.app.state.projects.save_project(project)
            saved_path = f"project://{req.project_id}/{req.filename}"
        else:
            os.makedirs(WORKSPACE_DIR, exist_ok=True)
            # Defend against path traversal in filename.
            safe_name = os.path.basename(req.filename)
            saved_path = os.path.join(WORKSPACE_DIR, safe_name)
            with open(saved_path, "w") as f:
                f.write(code_clean)

    execution_result = None
    if req.run and (req.language or "").lower() == "python":
        if not _exec_allowed():
            execution_result = {
                "error": "Code execution is disabled. Set PROSPER_ALLOW_CODE_EXEC=true to enable.",
                "success": False,
            }
        else:
            execution_result = await asyncio.to_thread(_run_python, code_clean)

    sensory.append_message("user", f"/code: {req.task}")
    sensory.append_message("assistant", f"Generated {req.language} code ({len(code_clean)} chars)")

    return {
        "task_id": task_id,
        "language": req.language,
        "code": code_clean,
        "filename": saved_path,
        "execution_result": execution_result,
        "memory_used": memory_used,
        "status": "CODE_READY",
        "next_actions": [
            "Call /act to deploy via browser automation",
            "Call /connect with target=vercel to deploy",
            "Call /connect with target=github to push to repo",
        ],
    }


async def _retrieve_memory_context(
    app_state, *, task: str, language: str,
    topics: Optional[List[str]], top_k: int, candidate_pool: int,
) -> tuple[str, List[dict]]:
    """
    Pull crystals matching `topics` (default: [language]) from the memory
    layers and format them as an LLM context block. Returns (block, citations).
    """
    semantic = getattr(app_state, "semantic", None)
    graph    = getattr(app_state, "graph", None)
    working  = getattr(app_state, "working", None)
    if not (semantic and graph and working):
        return "", []

    target_topics = {t.lower() for t in (topics or [language])}
    target_tags   = {f"topic:{t}" for t in target_topics} | target_topics

    retriever = MemoryRetriever(semantic, graph, working)
    pipeline  = await retriever.retrieve(
        query=task,
        top_k=max(top_k * 3, 12),         # over-fetch so the tag filter has room
        candidate_pool=candidate_pool,
        use_graph=True,
        graph_depth=1,
        use_rerank=True,
        debug=False,
    )

    crystals = pipeline.get("crystals") or []
    # Tag-filter: keep only crystals tagged for the target language/topic.
    matches = [
        c for c in crystals
        if any((str(t) or "").lower() in target_tags for t in (c.get("tags") or []))
    ][:top_k]

    if not matches:
        return "", []

    snippets = []
    citations = []
    for c in matches:
        snippet = (c.get("text") or c.get("summary") or c.get("content") or "")[:1200]
        title   = c.get("title") or c.get("crystal_id") or "Crystal"
        snippets.append(f"### From: {title}\n{snippet}")
        citations.append({
            "crystal_id": c.get("crystal_id") or c.get("id"),
            "title":      title,
            "tags":       c.get("tags", []),
            "score":      c.get("score") or c.get("rerank_score"),
        })

    block = (
        "\n\n**Learned-Knowledge Context** "
        f"(top {len(snippets)} of {len(crystals)} retrieved, filtered to "
        f"topics={sorted(target_topics)}):\n\n"
        + "\n\n".join(snippets)
        + "\n\n— Use the patterns/APIs above when they apply. Cite the crystal "
          "title in a comment when you borrow a non-obvious idea."
    )
    return block, citations


@router.post("/run", summary="Execute existing code directly")
async def run_code(body: dict, request: Request):
    if not _exec_allowed():
        raise HTTPException(
            status_code=403,
            detail="Code execution is disabled. Set PROSPER_ALLOW_CODE_EXEC=true to enable.",
        )
    code_str = body.get("code", "")
    language = body.get("language", "python")
    if not code_str:
        raise HTTPException(status_code=400, detail="No code provided.")
    if language.lower() == "python":
        result = await asyncio.to_thread(_run_python, code_str)
    else:
        result = {"error": f"Direct execution for {language} not yet supported. Use /act."}
    return {"status": "EXECUTED", "result": result}


def _strip_fences(text: str, lang: str) -> str:
    lines = text.strip().split("\n")
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines)


def _run_python(code: str) -> dict:
    with tempfile.NamedTemporaryFile(suffix=".py", delete=False, mode="w", dir="/tmp") as f:
        f.write(code)
        tmp_path = f.name
    
    # Set restrictive permissions on temp file (owner read/write only)
    try:
        os.chmod(tmp_path, 0o600)
    except Exception:
        pass
    
    # Minimal env: NO API keys, NO PROSPER_SECRET_KEY, NO Google/GitHub/Vercel
    # tokens are passed to the executed script. Even if the LLM-generated code
    # tries to read os.environ and exfiltrate it, there's nothing sensitive there.
    minimal_env = {
        "PATH": os.getenv("PATH", "/usr/local/bin:/usr/bin:/bin"),
        "HOME": "/tmp",
        "LANG": os.getenv("LANG", "C.UTF-8"),
        "LC_ALL": os.getenv("LC_ALL", "C.UTF-8"),
        "PYTHONIOENCODING": "utf-8",
        # Block accidental Python user-site escalation.
        "PYTHONNOUSERSITE": "1",
        # Use temp directory (no access to home)
        "TMPDIR": "/tmp",
    }
    try:
        result = subprocess.run(
            ["python3", "-I", tmp_path],  # -I = isolated mode (ignores PYTHONPATH, user site)
            capture_output=True, text=True, timeout=30,
            env=minimal_env,
            cwd="/tmp",
        )
        return {
            "stdout": result.stdout,
            "stderr": result.stderr,
            "returncode": result.returncode,
            "success": result.returncode == 0,
        }
    except subprocess.TimeoutExpired:
        return {"error": "Execution timed out (30s limit)", "success": False}
    except Exception as e:
        return {"error": "Execution failed", "success": False}
    finally:
        try:
            os.unlink(tmp_path)
        except Exception as e:
            print(f"Warning: Failed to cleanup temp file {tmp_path}: {e}")
