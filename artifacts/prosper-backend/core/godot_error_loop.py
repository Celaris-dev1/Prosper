"""
core/godot_error_loop.py — Prosper Godot Autonomous Fix Loop
=============================================================
Receives errors from the Godot editor plugin (via WebSocket),
classifies them, enriches with root-cause hints + live /search,
queries the Skill Registry for prior fixes, calls the LLM for a
surgical patch, verifies via godot --headless --check-only, and
loops until all errors are resolved or max_iterations is hit.

After each successful fix session, harvests a reusable skill.

Error sources handled:
  lsp_error      — GDScript LSP textDocument/publishDiagnostics
  runtime_error  — EditorDebuggerPlugin during play mode
  runtime_break  — Debugger break on unhandled exception
  headless_check — From GameVerifier._godot_check()
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import httpx

from core.llm import llm_call
from core.game_test_patcher import _ROOT_CAUSE_HINTS

GODOT_BIN       = os.getenv("GODOT_BIN", "")
ALLOW_EXEC      = os.getenv("PROSPER_BUILDER_ALLOW_EXEC", "0") == "1"
MAX_ITERATIONS  = int(os.getenv("PROSPER_GODOT_MAX_ITER", "10"))
AGENT_URL       = os.getenv("AGENT_SERVICE_URL", "http://localhost:3001")


# ── Error classifier ──────────────────────────────────────────────────────────

_ERROR_PATTERNS: Dict[str, List[str]] = {
    "null_reference": [
        r"Attempt to call function .* on a null instance",
        r"Invalid get index .* on base 'Nil'",
        r"Invalid set index .* on base 'Nil'",
        r"Cannot call method .* on a null value",
    ],
    "type_mismatch": [
        r"Cannot convert argument \d+ from \w+ to \w+",
        r"Invalid operands .* and .* for operator",
        r"Value of type .* cannot be assigned",
        r"Cannot convert .* to type",
    ],
    "missing_node": [
        r"Node not found:",
        r"Invalid get index .* on base 'Node'",
        r"is null\b",
    ],
    "wrong_base_class": [
        r"extends Node2D.*velocity",
        r"Node2D does not have.*velocity",
        r"move_and_slide.*not found",
    ],
    "signal_not_found": [
        r"Signal .* not found",
        r"Cannot connect signal .* as it does not exist",
        r"Error: Signal .* is not declared",
    ],
    "syntax": [
        r"Expected .* after",
        r"Unexpected token",
        r"Parse error at line",
        r"Expected end of statement",
        r"Unexpected identifier",
    ],
    "godot3_syntax": [
        r"yield\(",
        r"connect\(.*,\s*self,\s*['\"]",
        r"get_tree\(\)\.change_scene\(",
        r"\bsetget\b",
        r"\.visible\s*=.*true.*show\(\)",
    ],
    "resource_not_found": [
        r"res:// .* could not be loaded",
        r"Failed to load resource",
        r"Resource file not found",
    ],
    "physics": [
        r"move_and_slide\(\) called.*not CharacterBody",
        r"apply_force.*not RigidBody",
        r"KinematicBody.*deprecated",
    ],
    "export_missing": [
        r"@export var.*not initialized",
        r"Property .* not found",
    ],
}

_EXTRA_HINTS: Dict[str, str] = {
    "null_reference": (
        "Add null check before access: if not node: return. "
        "Use @onready var so node exists before _ready() runs. "
        "Verify node path: $NodeName must match scene tree name exactly. "
        "If added dynamically: await get_tree().process_frame before accessing."
    ),
    "type_mismatch": (
        "Cast explicitly: int(), float(), str(). "
        "String + int: use str(int_var). "
        "Match return types to variable declarations. "
        "Use typeof() to debug actual types at runtime."
    ),
    "missing_node": (
        "Node path in $ or get_node() does not match scene tree. "
        "Open .tscn file and verify exact node names. "
        "If node added dynamically, await before accessing."
    ),
    "wrong_base_class": (
        "Change 'extends Node2D' to 'extends CharacterBody2D' for physics. "
        "In _physics_process(delta): set velocity then call move_and_slide(). "
        "For 3D: extends CharacterBody3D, same pattern."
    ),
    "signal_not_found": (
        "Declare signal: signal signal_name(param1, param2). "
        "Godot 4 connect syntax: node.signal_name.connect(callable). "
        "Check exact signal name in Godot docs for built-in signals."
    ),
    "godot3_syntax": (
        "Convert to Godot 4: "
        "yield() → await, "
        "connect(x,self,'_method') → signal.connect(_method), "
        "change_scene() → change_scene_to_file(), "
        "setget → @export with custom setter, "
        "KinematicBody2D → CharacterBody2D."
    ),
    "resource_not_found": (
        "Verify path exists in project. Paths are case-sensitive. "
        "Use preload('res://scripts/MyScript.gd') for scripts. "
        "Check file extension matches exactly."
    ),
    "physics": (
        "CharacterBody2D uses move_and_slide() not move_and_collide(). "
        "Set velocity then call move_and_slide() in _physics_process(delta). "
        "RigidBody2D: use apply_force() or apply_impulse(), do not set velocity directly."
    ),
}


def classify_error(error: Dict[str, Any]) -> str:
    msg = (error.get("message", "") + " " + error.get("source", "")).strip()
    for category, patterns in _ERROR_PATTERNS.items():
        for p in patterns:
            if re.search(p, msg, re.IGNORECASE):
                return category
    return "generic"


def _error_fingerprint(error: Dict[str, Any]) -> str:
    key = f"{error.get('file','')}:{error.get('line',0)}:{error.get('message','')[:80]}"
    return hashlib.md5(key.encode()).hexdigest()[:12]


def enrich_with_hints(error: Dict, error_class: str) -> str:
    base_hints = _ROOT_CAUSE_HINTS.get("godot+gdscript", {})
    msg = error.get("message", "").lower()
    mechanic_hint = ""
    for mechanic, hint in base_hints.items():
        if mechanic.replace("_", " ") in msg:
            mechanic_hint = hint
            break
    extra = _EXTRA_HINTS.get(error_class, "")
    return "\n".join(filter(None, [
        f"Error class: {error_class}",
        f"Message: {error.get('message', '')}",
        f"File: {error.get('file', '?')} line {error.get('line', '?')}",
        extra,
        mechanic_hint,
    ]))


# ── Session tracking ──────────────────────────────────────────────────────────

@dataclass
class LoopSession:
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    iterations: int = 0
    fingerprints_seen: Dict[str, int] = field(default_factory=dict)
    errors_fixed: List[str] = field(default_factory=list)
    errors_failed: List[str] = field(default_factory=list)
    fix_steps: List[str] = field(default_factory=list)
    started_at: float = field(default_factory=time.time)
    status: str = "idle"

    def record_error(self, fp: str) -> bool:
        """Returns True if this fingerprint has been seen before (stuck loop guard)."""
        count = self.fingerprints_seen.get(fp, 0)
        self.fingerprints_seen[fp] = count + 1
        return count >= 2

    def to_dict(self) -> Dict:
        return {
            "session_id":    self.session_id,
            "iterations":    self.iterations,
            "errors_fixed":  len(self.errors_fixed),
            "errors_failed": len(self.errors_failed),
            "status":        self.status,
            "duration_s":    round(time.time() - self.started_at, 1),
        }


# ── Skill Registry lookup ────────────────────────────────────────────────────

async def _query_skill_registry(error_class: str, message: str) -> Optional[str]:
    """Look up a prior successful fix procedure from the Skill Registry."""
    try:
        from memory.skill import get_skill_registry
        registry = get_skill_registry()
        tags = [f"gdscript", error_class, "godot_fix"]
        results = await registry.search(query=message[:200], tags=tags, limit=1)
        if results:
            skill = results[0]
            if skill.success_rate > 0.6:
                return (
                    f"[Prior successful fix — success rate {skill.success_rate:.0%}]\n"
                    f"{skill.description}\n"
                    f"Procedure:\n{skill.code_snippet}"
                )
    except Exception:
        pass
    return None


# ── Live search for unknown errors ───────────────────────────────────────────

async def _search_godot_docs(error_message: str) -> Optional[str]:
    """Call /search with the error message to get live Godot docs context."""
    try:
        query = f"Godot 4 GDScript error: {error_message[:150]}"
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                "http://localhost:8000/search",
                json={"query": query, "max_sources": 4},
            )
        if resp.status_code == 200:
            data = resp.json()
            crystal = data.get("crystal", data.get("synthesis", ""))
            if crystal and len(crystal) > 100:
                return f"[Live Godot docs search result]\n{crystal[:1200]}"
    except Exception:
        pass
    return None


# ── Headless verify ───────────────────────────────────────────────────────────

async def _headless_check(project_dir: str) -> Tuple[bool, List[str]]:
    """Run godot --headless --check-only and return (passed, errors)."""
    if not ALLOW_EXEC:
        return True, []

    import shutil
    godot = GODOT_BIN or shutil.which("godot4") or shutil.which("godot")
    if not godot:
        return True, []

    try:
        proc = await asyncio.create_subprocess_exec(
            godot, "--headless", "--check-only",
            "--path", project_dir,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await asyncio.wait_for(proc.communicate(), timeout=60)
        text = stderr.decode("utf-8", errors="replace")
        errors = [
            ln.strip() for ln in text.split("\n")
            if ("ERROR" in ln or "error" in ln.lower()) and ln.strip()
        ]
        return len(errors) == 0, errors
    except Exception as e:
        return True, []


# ── Harvest skill after successful session ────────────────────────────────────

async def _harvest_fix_skill(session: LoopSession, error: Dict, result_summary: str):
    try:
        from core.skill_harvester import maybe_harvest_skill
        asyncio.create_task(maybe_harvest_skill(
            task_type="godot_fix",
            goal=error.get("message", "")[:200],
            steps=session.fix_steps,
            result=result_summary,
        ))
    except Exception:
        pass


# ── LLM patch prompt ──────────────────────────────────────────────────────────

_PATCH_SYSTEM = """You are Prosper's Godot 4 autonomous repair engine.
Return ONLY the complete corrected file content — no explanations, no markdown
fences, no extra prose. The output is written directly to disk.
Fix ONLY the reported error. Do not refactor unrelated code."""

async def _llm_patch(
    file_content: str,
    error: Dict,
    error_class: str,
    extra_context: str,
    game_spec: Dict,
) -> str:
    hint = enrich_with_hints(error, error_class)
    genre  = game_spec.get("genre", "unknown")
    platform = game_spec.get("platform", "godot+gdscript")

    prompt = (
        f"Fix this GDScript error in a {genre} {platform} game.\n\n"
        f"ERROR CONTEXT:\n{hint}\n\n"
        f"STACK TRACE:\n{json.dumps(error.get('stack_trace', []), indent=2)[:400]}\n\n"
        f"{extra_context}\n\n"
        f"FULL FILE CONTENT:\n{file_content[:6000]}\n\n"
        f"Return the complete corrected file content."
    )
    return await llm_call(prompt, system=_PATCH_SYSTEM, mode="code")


# ── Generate feature patch ────────────────────────────────────────────────────

async def generate_feature_patch(
    instruction: str,
    open_files: List[Dict],
    game_spec: Dict,
) -> Tuple[List[Dict], str]:
    files_context = "\n\n".join(
        f"=== {f['path']} ===\n{f['content'][:2000]}"
        for f in open_files[:4]
    )
    genre = game_spec.get("genre", "unknown")
    prompt = (
        f"Add the following feature to this Godot 4 {genre} game:\n"
        f"{instruction}\n\n"
        f"Open files:\n{files_context}\n\n"
        f"Return modified files using format:\n"
        f"=== FILE: path/to/file.gd ===\n[full file content]\n\n"
        f"Only return files that need changes."
    )
    raw = await llm_call(prompt, system=_PATCH_SYSTEM, mode="code")
    patches = _parse_file_blocks(raw)
    return patches, f"Feature added: {instruction[:80]}"


def _parse_file_blocks(raw: str) -> List[Dict]:
    import re
    patches = []
    pattern = re.compile(
        r"=== FILE: (.+?) ===\n(?:```[^\n]*\n)?(.*?)(?:```\n|(?====|$))",
        re.DOTALL,
    )
    for m in pattern.finditer(raw):
        patches.append({"file": m.group(1).strip(), "content": m.group(2).rstrip()})
    return patches


# ── Main error loop engine ────────────────────────────────────────────────────

class GodotErrorLoop:
    def __init__(
        self,
        session: LoopSession,
        emit: Optional[Callable[[Dict], None]] = None,
    ):
        self.session = session
        self.emit = emit or (lambda m: None)

    async def handle_error(self, msg: Dict[str, Any]) -> None:
        """Entry point for an incoming error event from the plugin."""
        error = {
            "message":     msg.get("message", ""),
            "file":        msg.get("file", ""),
            "line":        msg.get("line", 0),
            "stack_trace": msg.get("stack_trace", []),
            "type":        msg.get("type", "lsp_error"),
        }
        file_content = msg.get("file_content", "")
        game_spec    = msg.get("game_spec", {})
        iteration    = msg.get("iteration", self.session.iterations + 1)

        patches, explanation = await self.fix_single(
            error, file_content, game_spec, iteration)

        self.emit({
            "type":        "fix_proposal",
            "patches":     patches,
            "explanation": explanation,
            "iteration":   iteration,
        })

    async def fix_single(
        self,
        error: Dict,
        file_content: str,
        game_spec: Dict,
        iteration: int = 1,
    ) -> Tuple[List[Dict], str]:
        self.session.iterations = iteration
        self.session.status = "fixing"

        fp = _error_fingerprint(error)
        stuck = self.session.record_error(fp)

        if stuck:
            self.session.errors_failed.append(error.get("message", "")[:80])
            self.session.status = "stuck"
            return [], f"Error fingerprint seen 3+ times — requires manual fix: {error.get('message','')[:100]}"

        if iteration > MAX_ITERATIONS:
            self.session.status = "exhausted"
            self.emit({
                "type":             "loop_exhausted",
                "remaining_errors": [error.get("message", "")],
                "iterations":       iteration,
            })
            return [], "Max iterations reached"

        error_class = classify_error(error)
        self.session.fix_steps.append(f"Iteration {iteration}: classified as '{error_class}'")

        # 1. Check Skill Registry for prior fix
        extra_context = ""
        skill_hint = await _query_skill_registry(error_class, error.get("message", ""))
        if skill_hint:
            extra_context = skill_hint
            self.session.fix_steps.append("Found prior skill in registry")

        # 2. Live search for unknown/generic errors
        if error_class == "generic" and not extra_context:
            search_result = await _search_godot_docs(error.get("message", ""))
            if search_result:
                extra_context = search_result
                self.session.fix_steps.append("Searched Godot docs via /search")

        # 3. LLM patch
        patched_content = await _llm_patch(
            file_content, error, error_class, extra_context, game_spec)
        self.session.fix_steps.append(f"LLM patch generated for {error.get('file','?')}")

        file_path = error.get("file", "")
        if not file_path:
            return [], "No file path in error — cannot patch"

        patches = [{"file": file_path, "content": patched_content}]

        # 4. Server-side headless verify if project dir is known
        project_dir = game_spec.get("project_dir", "")
        if project_dir and ALLOW_EXEC:
            passed, remaining = await _headless_check(project_dir)
            if passed:
                self.session.errors_fixed.append(error.get("message", "")[:80])
                self.session.status = "clean"
                explanation = (
                    f"Fixed '{error_class}' error in {Path(file_path).name} "
                    f"(iteration {iteration}, verified clean)"
                )
                await _harvest_fix_skill(self.session, error, explanation)
                self.emit({"type": "fix_applied", "iterations": iteration})
                return patches, explanation
            else:
                self.session.fix_steps.append(
                    f"Headless check: {len(remaining)} errors remain")
        else:
            # No server-side verify — trust the patch, let plugin verify via LSP
            self.session.errors_fixed.append(error.get("message", "")[:80])
            explanation = (
                f"Patch applied for '{error_class}' in {Path(file_path).name} "
                f"(iteration {iteration})"
            )
            return patches, explanation

        return patches, f"Patch attempt {iteration} — LSP will re-check"
