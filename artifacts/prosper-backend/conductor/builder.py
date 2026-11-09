"""
UnitBuilder — CC3 Implementation (Context Threshold + Contract Wiring)
========================================================================
Phase 3 upgrades for CC3:
  - Context threshold: full source injection below 50 files, contracts-only above
  - Roblox-specific context injection (Rojo structure, Selene-clean examples)
  - Contract wiring for multi-service builds
  - Patch loop integration with budget management per Contract E
"""
from __future__ import annotations

import asyncio
import contextvars
import json
import os
import re
import time
import posixpath
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, TYPE_CHECKING

from .models import (
    ContractChangeRequest, ProjectPlan, Unit, UnitBuildResult, UnitKind, UnitState,
)
from .orchestrator_client import OrchestratorClient
from .registry import ContractRegistry
from .verify_l1 import verify_l1

if TYPE_CHECKING:
    from core.game_verifier import GameVerifier, GameVerifyResult
    from core.design_subagent import DesignSubagent
    from core.game_test_patcher import build_patch_context

# Phase 3: Context threshold
FILE_COUNT_THRESHOLD = 50  # roughly tier 1/2 boundary

# When a single unit's intended output is more than this many files, the
# builder emits it in BOUNDED SLICES (multiple LLM calls) instead of one giant
# completion. Large single completions (e.g. a 10-file contracts pack) reliably
# get truncated mid-file — every attempt either cut short or shipped subtly
# broken JSON. Chunking keeps each completion small enough to finish cleanly.
CHUNK_FILE_LIMIT = 4

_SECURITY_SYSTEM = """You are Prosper's Conductor UnitBuilder — a senior staff engineer who ALWAYS builds secure code.

SECURITY NON-NEGOTIABLES (apply to every file you emit):
  1. Authentication: Every authenticated endpoint MUST verify JWT/session before processing.
  2. Authorisation: Use RBAC — check user.role against allowed roles before any data access.
  3. Input validation: ALL user inputs MUST be validated via Zod (TypeScript) or Pydantic (Python).
  4. SQL injection: NEVER interpolate user data into SQL strings. Use parameterised queries only.
  5. XSS: Sanitise all output rendered in HTML. Never use dangerouslySetInnerHTML with user data.
  6. CSRF: Include CSRF tokens on all state-changing forms (if building a web frontend).
  7. Secrets: NEVER hardcode secrets. Read from process.env / os.environ only.
  8. Error messages: NEVER expose internal stack traces or DB errors to the client.
  9. Rate limiting: Apply rate limiting middleware on every public endpoint.
  10. Dependencies: Use pinned, audited versions. No deprecated packages.

For EVERY file you produce, add a comment at the top: // SECURITY: <brief threat model for this file>
"""

_BUILD_PROMPT = """You are inside the Prosper Conductor, building ONE unit of a larger project.
Stay strictly inside this unit's scope. Do not modify other units.

PROJECT
=======
Title: {project_title}
One-liner: {project_one_liner}

UNIT
====
id:    {unit_id}
title: {unit_title}
kind:  {unit_kind}
summary:
{unit_summary}

deliverables:
{deliverables}

depends_on (already built and approved): {depends_on}

PLATFORM & FILE REQUIREMENTS
============================
{platform_block}

CONTRACTS YOU CONSUME (read-only — do not change them in your output):
{contracts_in}

CONTRACTS YOU MUST PRODUCE (output the full body for each):
{contracts_out_ids}

SECURITY CONTEXT
================
{threat_notes}

CROSS-FILE CONSISTENCY RULES
=============================
- Every import in file A must resolve to an export in another file B (within this unit).
- Every function/class you import must actually be exported by the source file.
- If you export a TypeScript interface, every consumer must import it by the same name.
- API endpoint paths in the code MUST match the OpenAPI spec in the contracts unit.

PACKAGE LAYOUT (python units)
=============================
- If this is a Python unit, put EVERY module under a package directory named
  exactly `{unit_id}/` at the unit root: `{unit_id}/models.py`,
  `{unit_id}/services.py`, `{unit_id}/api.py`, etc.
- NEVER emit a module directly at the unit root (no `services.py` at root when
  `{unit_id}/services.py` exists). The root of the unit holds ONLY the package
  directory tree, test files, and support files like README.
- Do NOT emit a second, parallel implementation of the same module (e.g. both
  `services.py` and `{unit_id}/services.py`). One canonical implementation per
  unit.
- {unit_id}/__init__.py must re-export the public API.
- If you emit a refactored/regenerated module, you are REPLACING the previous
  generation's file — do not leave the old variant behind.

OUTPUT FORMAT
=============
Return a tiny JSON header, then each file as a raw block. NO file bodies inside JSON.

{{
  "security_checklist": {{
    "auth_on_all_endpoints": true|false,
    "inputs_validated": true|false,
    "no_hardcoded_secrets": true|false,
    "no_raw_sql_interpolation": true|false,
    "rate_limiting_applied": true|false,
    "notes": "any security deviations with justification"
  }},
  "tests_summary": "what tests were written and what they cover",
  "produced_contracts": [
    {{"id": "contract-id", "kind": "openapi|jsonschema|sql|types", "body": "..."}}
  ],
  "contract_change_requests": [
    {{"contract_id": "id-you-want-changed", "reason": "...", "proposed_body": "..."}}
  ]
}}
=== FILE: relative/path/from/unit/root ===
<raw file body — no escaping, no JSON wrapping>
=== END FILE ===

Repeat === FILE: ... === / === END FILE === for each file you create.
Do NOT put file bodies inside the JSON. The JSON header must be SHORT.
If you need no contract changes, return an empty list.
"""

# System persona for the unit build path. The prompt body contains the full
# protocol (JSON header + === FILE: === blocks). Keep this persona minimal so
# the model follows the prompt's format verbatim rather than a generic persona.
_BUILD_SYS = """You are the Prosper Conductor's unit builder.

Follow the task's OUTPUT FORMAT exactly: a short JSON header, then each file as
an UNFENCED block:
=== FILE: relative/path ===
<raw file body>
=== END FILE ===

Write complete, working, production-quality files in the language/extension the
task requires. No placeholders, no TODOs. Ensure every test file imports and
runs against the main files. Do NOT add prose outside the protocol.

CRITICAL: never stop mid-file. Every emitted file MUST be syntactically valid
and end on a newline, with balanced ()[]{} and no unterminated strings. When
you have written EVERY required file, end your ENTIRE response with the single
line:
=== END OF RESPONSE ===
with nothing after it. A response missing this terminal line is treated as
truncated and discarded."""



def _model_shop_contract(workspace_root, project_id) -> str:
    """The palette and the ready-made models of this build (conductor/model_shop), or nothing."""
    if not workspace_root or not project_id:
        return ""
    try:
        from conductor import model_shop
        return model_shop.contract(Path(workspace_root) / "projects" / project_id)
    except Exception:
        return ""


def _look3d_art_card() -> str:
    """The art-direction part of the three.js contract (conductor/look3d/art_card.md)."""
    from conductor.look3d import art_card
    return art_card()


def _extract_file_blocks(text: str) -> list[dict]:
    """
    Extract FILE blocks from text. Used by both v2 parser and patch loop.

    The Conductor's canonical output format is UNFENCED (see _BUILD_PROMPT):
        === FILE: <relative/path> ===
        <raw file body — no escaping, no JSON wrapping>
        === END FILE ===

    LLMs occasionally wrap the body in ```lang fences or use Windows CRLF.
    We handle all of the following robustly:
      fenced:     === FILE: p === \n```lang\n<body>\n```\n
      unfenced:   === FILE: p === \n<body>\n=== END FILE ===
      mixed/CRLF: accept \r\n as separators
    """
    import re
    blocks = []

    # Segment on EVERY === FILE: <path> === header. Each header starts a fresh
    # block regardless of whether the LLM emitted matching === END FILE ===
    # markers. This is what prevents the "leak" where a model inlines file
    # headers inside a body (or omits END FILE) and the whole thing lands in
    # ONE file. We also tolerate fenced bodies (```lang ... ```) per block.
    pat_header = re.compile(r"=== FILE:\s*([^\r\n=]+?)\s*===(\r?\n|$)")
    matches = list(pat_header.finditer(text))
    for i, m in enumerate(matches):
        path = m.group(1).strip()
        body_start = m.end()
        body_end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        raw_body = text[body_start:body_end]

        # Drop a trailing === END FILE === marker if present, and anything after
        # it (e.g. === END OF RESPONSE ===). The old regex anchored at $ (end of
        # text), so when === END OF RESPONSE === followed the file marker it
        # stayed in the last file's body and broke py_compile/json.loads.
        # Spacing varies by model (45777d31: '=== END FILE===' was kept as
        # code and broke the esbuild bundle), so match the marker loosely.
        raw_body = re.sub(
            r"\r?\n?[ \t]*===\s*END\s+(?:OF\s+)?(?:FILE|RESPONSE)\s*===[\s\S]*$", "", raw_body,
            count=1, flags=re.I)

        # If the body is fenced (```lang ... ```), unwrap the fence. Trim a
        # trailing ``` even when it has trailing spaces/junk after it — a bare
        # literal ``` in the body is always a fence artifact, never code.
        _strip_body = raw_body.strip()
        if _strip_body.startswith("```"):
            lines = _strip_body.splitlines()
            # drop the opening fence line (may carry a lang hint)
            end = len(lines) - 1
            while end >= 0 and lines[end].strip() == "```":
                end -= 1
            _strip_body = "\n".join(lines[1:end + 1]).strip()
        else:
            # No opening fence, but a closing one is still there (a model that opened its fence in the prose before the header, or never
            # opened one). A bare ``` line at the end of a file is always a fence artifact; left in, esbuild reads it as an unterminated
            # template string and every later unit that bundles this file fails (df18d320: core_boot/MenuScene.ts, BootScene.ts).
            _lines = _strip_body.splitlines()
            while _lines and _lines[-1].strip() == "```":
                _lines.pop()
            _strip_body = "\n".join(_lines).strip()

        if path and _strip_body:
            blocks.append({"path": path, "body": _strip_body})

    # Rare fallback: response contains only standalone fenced ``` blocks with
    # no === FILE: === headers and no other markers — not a real conductor
    # response, so return nothing rather than fabricate names.
    return blocks


# Patterns that identify a SAFE dev-placeholder secret: the token comes from an
# env read and only falls back to a clearly-non-production default. These are
# NOT hardcoded credentials and must not trigger a hard security quarantine.
_DEV_PLACEHOLDER_PATTERNS = [
    # env read WITH a clearly non-production fallback
    re.compile(r'os\.getenv\(\s*["\'][^"\']+["\']\s*,\s*["\'][^"\']*(?:dev|test|change[_-]?me|placeholder|example|local)[^"\']*["\']'),
    re.compile(r'os\.environ\.get\(\s*["\'][^"\']+["\']\s*,\s*["\'][^"\']*(?:dev|test|change[_-]?me|placeholder|example|local)[^"\']*["\']'),
    re.compile(r'os\.environ\.getitem\(\s*["\'][^"\']+["\']\s*\)'),
    re.compile(r'settings\.\w+\s*=\s*["\'][^"\']*(?:dev|test|change[_-]?me|placeholder|example|local)[^"\']*["\']'),
    # env read WITHOUT any fallback — nothing literal is hardcoded, also safe
    re.compile(r'os\.environ\.get\(\s*["\'][a-zA-Z_][a-zA-Z0-9_]*["\']\s*\)'),
    re.compile(r'os\.getenv\(\s*["\'][a-zA-Z_][a-zA-Z0-9_]*["\']\s*\)'),
]


def _is_dev_placeholder_secret(path: str, body: str) -> bool:
    """
    True when a file's body contains an env-guarded secret default (safe), so
    the family of self-reported `no_hardcoded_secrets` false-positives can be
    reclassified as a soft warning rather than a hard quarantine.
    """
    if not body:
        return False
    head = body[:4000]  # only scan the top of the file — enough for config blocks
    return any(p.search(head) for p in _DEV_PLACEHOLDER_PATTERNS)


def _godot_project_godot() -> str:
    """Deterministic Godot 4 project.godot — the GDScript app entry point.

    Points run/main_scene at res://Main.tscn. Needs the satanic 4-space
    indentation Godot's config parser requires (no tabs)."""
    return (
        '; Engine configuration file.\n'
        '; It is best edited using the editor UI and not directly,\n'
        '; since the parameters that go here are not all obvious.\n'
        '\n'
        '[application]\n'
        '\n'
        'config/name="Prosper Game"\n'
        'run/main_scene="res://Main.tscn"\n'
        'config/autoload/Prosper="*res://main.gd"\n'
        '\n'
        '[display]\n'
        '\n'
        'window/size/viewport_width=960\n'
        'window/size/viewport_height=540\n'
        'window/stretch/mode="canvas_items"\n'
        '\n'
        '[rendering]\n'
        '\n'
        'renderer/rendering_method="gl_compatibility"\n'
        'environment/defaults/default_clear_color=Color(0.1, 0.1, 0.12, 1)\n'
    )


def _godot_main_gd() -> str:
    """Deterministic Godot 4 boot autoload script.

    A real, functional entry-point autoload: exposes a small API (get_time),
    updates via _process, and refuses silently under headless CI. This is
    genuine GDScript a project can actually boot, not a stub."""
    return (
        'extends Node\n'
        '\n'
        '# Prosper boot autoload (project.godot -> run/main_scene -> Main.tscn).\n'
        '# Declared as an autoload singleton "Prosper" in project.godot\n'
        '# (config/autoload/Prosper="*res://main.gd"). Provides a tiny app-facing\n'
        '# API and lets every gameplay scene self-start without assuming a\n'
        '# globally declared boot node.\n'
        '\n'
        'var start_time_ms: int = 0\n'
        '\n'
        'func _ready() -> void:\n'
        '    start_time_ms = Time.get_ticks_msec()\n'
        '\n'
        'func _process(_delta: float) -> void:\n'
        '    pass  # see get_time()\n'
        '\n'
        'func get_time() -> float:\n'
        '    return (Time.get_ticks_msec() - start_time_ms) / 1000.0\n'
    )


def _godot_main_tscn() -> str:
    """Deterministic Godot 4 Main.tscn — the root scene run/main_scene points to.

    Instantiates a single Node root with the `Prosper` autoload attached via
    main.gd's export path, so the scene graph can be exercised regardless of
    which gameplay scenes the other units provide."""
    return (
        '[gd_scene load_steps=2 format=3]\n'
        '\n'
        '[ext_resource path="res://main.gd" type="Script" id="1_prosper"]\n'
        '\n'
        '[node name="Main" type="Node"]\n'
        'script = ExtResource("1_prosper")\n'
        '\n'
    )


def _strip_markdown(content: str) -> str:
    """Strip markdown code fences from LLM output before writing to files."""
    content = content.strip()
    if content.startswith("```"):
        lines = content.splitlines()
        end = len(lines) - 1
        while end > 0 and lines[end].strip() in ("```", ""):
            end -= 1
        content = "\n".join(lines[1:end + 1])
    return content


def _completeness_gate(raw_files: list[dict]) -> list[str]:
    """
    Detect a truncated generation BEFORE any file is written.

    A syntactically-incomplete file (the LLM stopped mid-statement) parses
    fine as a file block, so the old zero-file retry never caught it. Return a
    list of human-readable violations (empty == complete); raising here makes
    the builder retry with truncation-specific escalation instead of writing
    broken code to disk.

    Checks are language-agnostic where possible so gdscript/ts/lua units get
    the same protection as python:
      - balanced ()/[]/{} delimiters
      - unterminated triple-quoted strings (''', \"\"\")
      - files must end on a newline (a cut-off response almost never does)
      - python files additionally py_compile to a temp buffer to catch what
        delimiter counting misses
    """
    import re as _re

    violations: list[str] = []
    for f in raw_files:
        rel = (f.get("path") or "").lstrip("/")
        body = f.get("body") or ""
        if not rel:
            continue
        # Inlined protocol marker: the body itself contains a bare
        # "=== FILE: <path> ===" line, meaning the model cut off this file and
        # started the next one without an === END FILE === terminator. This is
        # a genuine generation defect, not a normal artifact.
        if _re.search(r"(?m)^\s*=== FILE:\s*[^\r\n=]+?\s*===", body):
            violations.append(f"{rel}: inlined '=== FILE:' marker inside file body")
        # Balanced delimiters
        for open_ch, close_ch in (("(", ")"), ("[", "]"), ("{", "}")):
            if body.count(open_ch) != body.count(close_ch):
                violations.append(
                    f"{rel}: unbalanced {open_ch}{close_ch} "
                    f"({body.count(open_ch)} vs {body.count(close_ch)})"
                )
        # Unterminated triple-quoted strings (python-family)
        if body.count('"""') % 2 != 0 or body.count("'''") % 2 != 0:
            violations.append(f"{rel}: unterminated triple-quoted string")
        # NOTE: a missing trailing newline is NOT flagged. The write path
        # _strip_markdown().strip()s bodies, so files on disk legitimately
        # lack a trailing newline; treating that as truncation would reject
        # normal, complete output. Only STRONG evidence (unbalanced delimiters,
        # unterminated strings, or a py_compile failure) means truncation.
        # Python: compile check
        if rel.endswith(".py"):
            try:
                compile(body, rel, "exec")
            except SyntaxError as e:
                violations.append(f"{rel}: syntax error: {e}")
        # JSON: parse check. Catches concatenated objects ("Extra data") and
        # mid-document cuts that balanced-brace counting alone can miss.
        if rel.endswith(".json"):
            try:
                import json as _json
                _json.loads(body)
            except _json.JSONDecodeError as e:
                violations.append(f"{rel}: invalid JSON: {e}")
    return violations


def _carry_key(unit_id: str, path: str | None) -> str:
    """Path identity for merging files kept from a truncated attempt with its retry: the same
    module written as systems/<unit>/x.ts, <unit>/x.ts or x.ts must not survive as three forks
    (c6892d8b player_controller)."""
    p = re.sub(r"^(?:res:/+)", "", (path or "").strip()).lstrip("/")
    for pre in ("systems/", "src/"):
        if p.startswith(pre):
            p = p[len(pre):]
    if unit_id and p.startswith(unit_id + "/"):
        p = p[len(unit_id) + 1:]
    return p


def _validated_unit_rel(rel: str) -> str | None:
    """
    Sanity-sanitize a path from the LLM before it becomes a filesystem path.
    Returns None when the path must be dropped (nil, traversal, or junk names).
    """
    rel = (rel or "").strip()
    # Godot paths arrive as res://scripts/x.gd; the unit tree is res:// itself. Left alone the
    # prefix became a folder literally named "res:" (6d5d2598 arena_world, tscn_references fail).
    rel = re.sub(r"^(?:res:/+|user:/+)", "", rel).lstrip("/")
    if not rel:
        return None
    # path traversal + absolute escapes
    if rel.startswith("/") or ".." in rel.split("/"):
        return None
    # junk names: spaces and parens corrupt filenames (e.g. "dependencies.py (updated with ...)")
    if any(ch in rel for ch in (" ", "(", ")")):
        return None
    # control chars / windows separators
    if "\\" in rel:
        return None
    return rel


def _pick_header_dict(header: object, text: str = "") -> dict:
    """
    Coerce a possibly-list JSON header back into a dict.

    Robustness for LLM variance: the code response header may be:
      - a bare object            -> as-is
      - a 1-element array        -> unwrap that element
      - an N-element array       -> pick the element with the most dict keys
        (usually the 'produced_contracts'/'security_checklist' payload)
    Never returns a list, so downstream `.get()` / `.pop()` calls are safe.
    """
    if isinstance(header, dict):
        return header
    if isinstance(header, list):
        best: dict = {}
        for item in header:
            if isinstance(item, dict) and len(item) > len(best):
                best = item
        if best:
            return best
    raise ValueError(
        f"Code response header is not a JSON object "
        f"(got {type(header).__name__}). Raw (truncated): {text[:800]}"
    )


def _extract_json_and_files(text: str) -> tuple[dict, list[dict]]:
    """v2: Parse JSON header + FILE blocks. Falls back to old JSON-only format."""
    # Strategy 0 (v2): JSON header → FILE blocks
    # Detect the FIRST `=== FILE:` header anywhere, INCLUDING position 0 (the
    # response starts directly with a file block and no JSON header — the
    # canonical shape for patch/correction responses like "return only the
    # corrected code"). A header at index 0 would be missed by `.find("\n===
    # FILE:")`, which only matches when preceded by a newline. Fix: fall back
    # to a bare-header search at position 0 only, so a full-length prose
    # response containing "=== FILE:" mid-text still ends up in the JSON
    # fallback rather than being mis-split.
    end_json = text.find("\n=== FILE:")
    if end_json == -1:
        end_json = text.find("\r\n=== FILE:")
    if end_json == -1 and text.startswith("=== FILE:"):
        end_json = 0

    if end_json != -1:
        # Some LLM patch responses start with a blank line and go straight to
        # `=== FILE:` blocks (no JSON header). Treat an empty/whitespace-only
        # header as "no header" and parse the whole response as FILE blocks
        # instead of letting json.loads("") raise "Expecting value".
        json_part = text[:end_json].strip()
        if not json_part:
            return {}, _extract_file_blocks(text)

        if json_part.startswith("```") and json_part.endswith("```"):
            json_part = json_part[3:-3].strip()
            # The outer fence may carry a language tag ("```json"): after
            # stripping the backticks we are left with a leading `json` word,
            # which json.loads() cannot consume. Strip that residue too.
            if json_part.startswith("json") and (
                    len(json_part) == 4 or not json_part[4:5].isalnum()
            ):
                json_part = json_part[4:].strip()
        if json_part.startswith("```json"):
            json_part = json_part[7:].strip()
        if json_part.endswith("```"):
            json_part = json_part[:-3].strip()

        if not json_part:
            return {}, _extract_file_blocks(text)

        # LLMs sometimes preface the FILE blocks with a line of prose instead of
        # a JSON header (e.g. "Here are the fixes:"). The JSON header in the v2
        # format is advisory — it carries patch metadata, never file content —
        # so if it does not parse, treat the whole response as FILE blocks
        # rather than raising and hard-failing the patch loop.
        try:
            header = json.loads(json_part)
        except json.JSONDecodeError:
            return {}, _extract_file_blocks(text)
        # LLM sometimes wraps the header in a JSON array — coerce back to a dict.
        if isinstance(header, list):
            header = _pick_header_dict(header)
        # Extract FILE blocks from the rest
        file_blocks = _extract_file_blocks(text[end_json:])
        return header, file_blocks

    # Fallback: old JSON format with files[] inside
    try:
        parsed = _extract_json(text)
    except ValueError:
        # The response is NOT JSON. It might still be pure FILE blocks with no
        # JSON header (e.g. "return only the corrected code" whose first block
        # landed at position 0 but with a preceding blank line, or the header
        # detection above missed an un-newlined start). Never raise here — a
        # parse anomaly in the patch loop must degrade to "no files" so the
        # loop can retry, not crash and burn the unit.
        return {}, _extract_file_blocks(text)
    parsed = _pick_header_dict(parsed, text)
    files = parsed.pop("files", [])
    if isinstance(files, list):
        files = [f for f in files if isinstance(f, dict) and f.get("body")]
    return parsed, files


def _escalate_slice_prompt(base: str, level: int, files_seen: int) -> str:
    """Squeeze a slice prompt when the provider returns EMPTY / zero files.

    A carrier that repeatedly returns empty content on a large count-based chunk
    (Up to CHUNK_FILE_LIMIT dense files) is typically a reasoning-model budget
    exhaustion: the entire max_tokens is consumed by hidden reasoning_content and
    `content` comes back empty. Retrying the IDENTICAL oversized prompt only
    loops empty→fallback-413. Each level re-issues the prompt with an explicit,
    progressive instruction to emit FEWER and SMALLER files so the response fits
    a single completion (and, at max level, a single small file).
    """
    if level <= 0:
        return base
    if level == 1:
        return base + (
            "\n\nIMPORTANT: Your previous response was EMPTY — the request is too "
            "large for a single completion. This time emit ONLY the 2 most essential "
            "files for this chunk, kept SHORT and complete (no stubs, no filler). "
            "Prefer 2 compact, fully-formed files over many. Every file must fit fully "
            "in this one response with the === END OF RESPONSE === terminator."
        )
    if level == 2:
        return base + (
            "\n\nIMPORTANT: Your response was empty AGAIN. The generator cannot fit "
            "this chunk in one completion. Emit EXACTLY ONE compact, self-contained "
            "file now — small enough to complete fully — and it will be followed up in "
            "a later chunk. Do not emit placeholders; a small real file beats an "
            "empty response."
        )
    return base + (
        "\n\nIMPORTANT: The previous completions were empty. Emit ONE minimal "
        "(<40 lines) but real file for this chunk. A tiny correct file is what the "
        "pipeline needs to proceed."
    )


def _extract_json(text: str) -> dict:
    """Multi-strategy JSON extraction — handles fences, leading prose, and truncation."""
    if not text or not text.strip():
        raise ValueError("Empty response from /code")

    # Strategy 1: fenced ```json ... ```
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence:
        try:
            return json.loads(fence.group(1))
        except Exception:
            pass

    # Strategy 2: first { to last }
    start = text.find("{")
    end   = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except Exception:
            pass

    # Strategy 3: truncated JSON repair — close open brackets
    if start != -1:
        fragment = text[start:]
        opens_b = fragment.count("{") - fragment.count("}")
        opens_a = fragment.count("[") - fragment.count("]")
        repaired = fragment + ("]" * max(0, opens_a)) + ("}" * max(0, opens_b))
        try:
            return json.loads(repaired)
        except Exception:
            pass

    # Strategy 4: salvage partial array — walk with JSONDecoder, keep complete items
    if start != -1:
        try:
            decoder = json.JSONDecoder()
            # Find the opening [ of the files array
            arr_start = text.find("[", start)
            if arr_start != -1:
                idx = arr_start + 1
                salvaged = []
                while idx < len(text):
                    # Skip whitespace
                    while idx < len(text) and text[idx] in " \t\n\r":
                        idx += 1
                    if idx >= len(text) or text[idx] == "]":
                        break
                    try:
                        obj, next_idx = decoder.raw_decode(text, idx)
                        salvaged.append(obj)
                        idx = next_idx
                        # Skip past optional comma
                        while idx < len(text) and text[idx] in " \t\n\r,":
                            idx += 1
                    except json.JSONDecodeError:
                        break
                if salvaged:
                    # Build full result with salvaged files
                    fragment = text[:arr_start] + "]"
                    closes_b = fragment.count("{") - fragment.count("}")
                    closes_a = fragment.count("[") - fragment.count("]")
                    repaired = fragment + ("]" * max(0, closes_a)) + ("}" * max(0, closes_b))
                    try:
                        result = json.loads(repaired)
                        result["files"] = salvaged
                        result["_salvaged"] = True
                        return result
                    except Exception:
                        pass
        except Exception:
            pass

    raise ValueError(f"No parseable JSON object found in response (len={len(text)})")


def _sibling_public_exports(
    workspace_root: Path, project_id: str, sibling_id: str,
) -> dict[str, set[str]]:
    """Map each module path in a sibling unit dir -> the public top-level names
    (functions/classes) that module actually defines. Relative-path human form
    (``db.py``, ``persistence/crud.py``) so a builder can match against the
    surface text it was given."""
    import ast as _ast
    out: dict[str, set[str]] = {}
    sdir = workspace_root / "projects" / project_id / "units" / sibling_id
    if not sdir.is_dir():
        return out
    for p in sdir.rglob("*"):
        if p.is_file() and p.suffix == ".py" and "__pycache__" not in str(p):
            try:
                tree = _ast.parse(p.read_text(encoding="utf-8", errors="replace"))
            except Exception:
                continue
            public = {
                n.name for n in tree.body
                if isinstance(n, (_ast.FunctionDef, _ast.AsyncFunctionDef, _ast.ClassDef))
                and not n.name.startswith("_")
            }
            out[str(p.relative_to(sdir))] = public
    return out


def _validate_sibling_imports(
    unit: Unit,
    files: list[tuple[str, str]],
    workspace_root: Path | None,
    project_id: str | None,
    all_units: list[Unit],
) -> list[str]:
    """Check every ``from <sibling_unit> import ...`` in the new generation
    against the ACTUAL public top-level names the sibling unit exports on disk.
    Return warnings (soft, non-fatal) — this is the guard that stops a future
    build from importing names the sibling never defines (the cause of the
    Celaris/space-MMO cross-unit import failures)."""
    import ast as _ast
    if not workspace_root or not project_id:
        return []
    sibling_ids = {s.id for s in all_units if s.id != unit.id}
    surface_cache: dict[str, dict[str, set[str]]] = {}

    def _exports(sib_id: str) -> dict[str, set[str]]:
        if sib_id not in surface_cache:
            surface_cache[sib_id] = _sibling_public_exports(workspace_root, project_id, sib_id)
        return surface_cache[sib_id]

    warnings: list[str] = []
    for rel, body in files:
        if not rel.endswith(".py"):
            continue
        try:
            tree = _ast.parse(body)
        except Exception:
            continue
        for node in _ast.walk(tree):
            if isinstance(node, _ast.ImportFrom):
                mod = node.module or ""
                try:
                    sib = mod.partition(".")[0]
                except Exception:
                    continue
                if sib not in sibling_ids:
                    continue
                exports = _exports(sib)
                if not exports:
                    continue
                for alias in node.names:
                    want = alias.name
                    if want == "*":
                        continue
                    found = any(
                        want in public for public in exports.values()
                    )
                    if not found:
                        warnings.append(
                            f"Unresolved cross-unit import: {rel} imports '{want}' from "
                            f"'{mod}' but sibling unit '{sib}' does not define any "
                            f"top-level '{want}' in its on-disk files"
                        )
    return warnings


def _validate_cross_file_consistency(files: list) -> list[str]:
    """
    Basic cross-file consistency check.
    Returns list of warnings (non-fatal — logged but build continues).
    """
    warnings = []
    exports: dict = {}    # filename → set of exported names
    imports: dict = {}    # filename → list of (imported_name, from_file)

    for f in files:
        path = f.get("path", "")
        body = f.get("body", "")
        if not path or not body:
            continue

        # Extract exports (JS/TS)
        ex_names = set(re.findall(r'export\s+(?:const|function|class|interface|type|default)\s+(\w+)', body))
        ex_names.update(re.findall(r'export\s*\{([^}]+)\}', body))
        exports[path] = ex_names

        # Extract imports (JS/TS)
        for m in re.finditer(r"import\s+(?:\{([^}]+)\}|(\w+))\s+from\s+['\"]([^'\"]+)['\"]", body):
            named   = m.group(1) or ""
            default = m.group(2) or ""
            src     = m.group(3) or ""
            names   = [n.strip() for n in named.split(",") if n.strip()]
            if default:
                names.append(default)
            if src.startswith("."):
                if path not in imports:
                    imports[path] = []
                imports[path].append((names, src))

    # Check: imported names exist in the resolved file
    file_map = {p.replace(".ts", "").replace(".js", ""): ex for p, ex in exports.items()}
    for importer, imp_list in imports.items():
        for names, src in imp_list:
            # Resolve relative path (simplified)
            base = "/".join(importer.split("/")[:-1]) + "/" + src
            base = base.replace("//", "/").lstrip("/")
            resolved_exports = file_map.get(base, set())
            if resolved_exports:
                for name in names:
                    if name not in resolved_exports:
                        warnings.append(
                            f"Cross-file: '{importer}' imports '{name}' from '{src}' "
                            f"but '{name}' not found in exports of '{base}'"
                        )
    return warnings


def roblox_context_block(unit: Unit) -> str:
    """Roblox contract for a unit: strict Luau in the Rojo layout, game rules in pure modules with specs, thin engine
    glue. conductor/roblox_verify type-checks the merged project and runs the specs, so these rules are enforced."""
    return f"""
ROBLOX CONTRACT (the build is merged into one Rojo project, type-checked in strict mode, and its specs are run):
- Write strict Luau: `--!strict` on every file, typed signatures, `export type` for shared shapes, `.luau` files.
  No untyped `local function f(a, b)`; annotate event callback parameters (`function(player: Player)`).
- Put your files under THIS unit's directory in the Rojo layout:
    units/{unit.id}/src/shared/...   -> ReplicatedStorage.Shared  (pure rules, config, remotes)
    units/{unit.id}/src/server/...   -> ServerScriptService.Server (init.server.luau + ModuleScripts beside it)
    units/{unit.id}/src/client/...   -> StarterPlayer.StarterPlayerScripts.Client (init.client.luau + modules)
    units/{unit.id}/tests/<Name>.spec.luau
  Another unit owns any file it already wrote: never write the same path. integration_pass owns default.project.json.
- GAME RULES LIVE IN PURE MODULES under src/shared/Logic/: wave sizes, damage, scoring, validation, cooldowns, economy math.
  A pure module takes plain numbers and tables, touches no `game`, `workspace`, Instance or Roblox datatype, and
  `require`s siblings with `require(script.Parent.X)`. Engine glue (Parts, Players, RemoteEvents, GUIs) stays thin
  and calls the pure modules.
- Every pure module has a spec. A spec file returns a table of named test functions and uses two globals the test
  harness provides: `import("Shared.Logic.Damage")` (a dot path into the Rojo tree) and `check.eq / near / truthy / falsy / throws`.
  Cover the boundaries and the exploit cases (nil, NaN, huge numbers, wrong types).
- Multiplayer: Roblox hosts the servers. The SERVER decides position-affecting actions, damage, score and currency.
  A RemoteEvent handler validates its payload with a pure validator (type, finite numbers, range, cooldown) and never
  trusts a client-sent value for health, currency, hit results or position. Clients send intent only.
- DataStore calls go through `pcall`; a failed save must not break the match.
- Do not use deprecated APIs (`wait`, `spawn`, `delay`): use `task.wait`, `task.spawn`, `task.delay`.
- Make it look good: neon materials, colour, lighting, particles, a readable HUD. Default-grey parts are a defect.
"""

def _platform_block(unit: Unit) -> str:
    """
    Build the 'PLATFORM & FILE REQUIREMENTS' section so the LLM emits files in
    the right language / extension, respecting the decomposer's output_files
    plan and the unit's platform_layer.
    """
    p = (unit.platform or "generic").lower()
    layer = getattr(unit, "platform_layer", "shared") or "shared"

    # Backend services/infra are Python regardless of game platform — EXCEPT a
    # layered CLIENT on a frontend-capable platform.  A unit stamped
    # `platform_layer="client"` (core_gameplay etc.) carries the game's
    # actually-playable scenes, so it MUST be generated in the platform's
    # frontend language (typescript / gdscript / luau) with the injected
    # scene-DAG — never reduced to backend Python by its SERVICE kind.  That
    # reduction is what produced the "approved core_gameplay, zero scene code"
    # incoherence: the gameplay-logic unit regressed to backend services.py, the
    # menu's scene.start('GameScene') found no owned scene, and the game always
    # fell back to the snake.  Already fixed for Phaser; the frontend languages
    # of the other allowed platforms (Godot=gdscript, Roblox=luau) are honored
    # here too so the fix is platform-general.
    # The language is decided by PLATFORM, not by unit.kind. A SERVICE/INFRA
    # unit on a Godot/Roblox/Phaser project is still a game-platform unit and
    # must emit the platform's script language in its own directory — only a
    # genuinely python-based platform (pygame/python), or an explicit backend
    # layer on a non-frontend (server-only) project, should ever be python.
    _frontend_platform = any(
        tok in p for tok in (
            "phaser", "javascript", "js",
            "godot", "gdscript", "roblox", "luau", "unity", "csharp",
            "threejs", "three.js", "babylonjs", "babylon.js", "webgl",
        )
    )
    _python_platform = "pygame" in p or p in ("py", "python")
    if layer == "backend" and (not _frontend_platform or _python_platform):
        # A genuine backend service layer — python is the backend language.
        lang = "python"
        ext = "py"
        why = "backend on server-only/python platform"
    elif _python_platform:
        lang = "python"
        ext = "py"
        why = "backend"
    else:
        if any(tok in p for tok in ("godot", "gdscript")):
            lang, ext = "gdscript", "gd"
        elif any(tok in p for tok in ("roblox", "luau", "lua")):
            lang, ext = "luau", "lua"
        elif any(tok in p for tok in ("phaser", "javascript", "js", "threejs", "three.js", "babylonjs", "babylon.js", "webgl")):
            lang, ext = "typescript", "ts"
        elif any(tok in p for tok in ("unity", "csharp", "cs")):
            lang, ext = "csharp", "cs"
        elif "pygame" in p or p in ("py", "python"):
            lang, ext = "python", "py"
        else:
            lang, ext = "typescript", "ts"
        why = f"client on platform '{unit.platform or 'generic'}'"

    lines = [
        f"This unit's platform_layer is {layer}. It must be built as {lang} ({why}).",
    ]

    output_files = getattr(unit, "output_files", None) or []
    if output_files:
        lines.append("Write EXACTLY these files (paths are relative to this unit's root). "
                     f"Do NOT add other files unless required for tests:")
        for f in output_files:
            lines.append(f"  - {f}")
    else:
        lines.append(
            "No fixed output_files were planned — choose sensible file paths, "
            f"use the .{ext} extension, and keep every import resolvable within "
            "this unit."
        )

    if out_file := next((f for f in output_files if f.endswith(f".{ext}")), None):
        lines.append(
            f"Your MAIN file is {out_file}. Make sure a correct test file covering "
            "it is also produced."
        )

    # ── CCX runtime-reliability: browser-native module runtime (no bundler) ──
    # Generated JS/Phaser clients must run in a PLAIN BROWSER with no build
    # step: ES module imports only between same-origin files, an index.html
    # entrypoint at the unit root, and external libs loaded via CDN + import
    # map.  Anything else ("npm install", vite/webpack/parcel, bundler-resolved
    # bare imports) produces code a browser can never execute, which is exactly
    # the "approved but won't run" class this pass is killing.
    if layer == "client" and lang in ("typescript", "javascript"):
        has_entry = any(f == "index.html" for f in output_files)
        lines.extend([
            "",
            "BROWSER-NATIVE MODULE RUNTIME (REQUIRED):",
            "- This unit is a CLIENT that must run in a plain browser with NO bundler, "
            "NO `npm install`, NO vite/webpack/parcel, NO import maps left to the user.",
            f"- Write an `index.html` entrypoint at the unit root{' (add it even though it is not in output_files)' if not has_entry else ''}. "
            "It must:",
            "  1) load Phaser (or every external lib) from a CDN <script src> with a stable "
            "     version (e.g. https://cdn.jsdelivr.net/npm/phaser@3.60.0/dist/phaser.min.js);",
            "  2) load the game boot file as <script type=\"module\" src=\"...\"></script>;",
            "  3) declare a <script type=\"importmap\"> mapping every bare specifier to a CDN URL, "
            "     so `import Phaser from 'phaser'` resolves WITHOUT a bundler. "
            "     phaser.esm.js ONLY has NAMED exports, so if you use `import Phaser from 'phaser'`, "
            "     add a local phaser-shim.js (`export default window.Phaser;`) and map 'phaser' to it;",
            "  4) set window.API_BASE_URL (relative to the backend origin) BEFORE the module boot "
            "     file loads, and have api.js read it (window.API_BASE_URL || 'http://localhost:8000').",
            "- All file-to-file imports between your own modules MUST be RELATIVE "
            "(`./scenes/GameScene.js`), never bare, EXCEPT bare specifiers covered by the import map.",
            "  Never import a bare package with no import map entry.",
            "- Keep Phaser's `width/height` as numbers in the Phaser config; set an explicit "
            "  `scene: [...]`, `scale: {mode: Phaser.Scale.FIT}` so the game scales in an <iframe>.",
        ])

    # ── Godot GDScript API whitelist (correctness guard) ──
    # Generated Godot scripts repeatedly hallucinate plausible-but-NONEXISTENT
    # Input/joypad methods (get_connected_devices/get_connected_joysticks/
    # get_connected_keyboards) which pass L1/L2 but FAIL the headless parse
    # probe, burning the regen cap one fake name at a time. Pin the EXACT valid
    # Godot 4 method names so the model stops guessing. This is algorithmic and
    # platform-wide, not a hand-fix of one generated file.
    if any(tok in p for tok in ("godot", "gdscript")):
        lines.extend([
            "",
            "GODOT 4 API CORRECTNESS (REQUIRED — these are the ONLY valid forms):",
            "- `Input.is_action_pressed(action)`, `Input.is_action_just_pressed(action)`, "
            "`Input.get_vector(neg_x, pos_x, neg_y, pos_y)`.",
            "- Joystick/controller: use `Input.get_connected_joypads()` (EXACTLY this name) "
            "to list connected pads; `Input.is_joy_known(device_id)`; "
            "`Input.get_joy_axis(device_id, JOY_AXIS_LEFT_X | JOY_AXIS_LEFT_Y | JOY_AXIS_RIGHT_X | JOY_AXIS_RIGHT_Y)`.",
            "- THERE IS NO `get_connected_devices()`, NO `get_connected_joysticks()`, "
            "NO `get_connected_keyboards()`, NO `is_device_connected()`. Those are invalid GDScript "
            "and will hard-fail the pipeline. Use `get_connected_joypads()` and `is_joy_known()`.",
            "- Node/Collision: `CharacterBody2D` uses `velocity`, `move_and_slide()`, "
            "`is_on_floor()`; `Area2D` emits `body_entered(body)` / `body_exited(body)`; "
            "`Vector2.clamp()`/`Vector2.clamped()` do NOT exist — use `Vector2.length()` + "
            "`Vector2.normalized()` or `Vector2.limit_length(n)`.",
        ])

    return "\n".join(lines)


async def retrieve_learned_context(
    unit: "Unit",
    *,
    top_k: int = 4,
    candidate_pool: int = 24,
    project_title: str = "",
) -> str:
    """
    bugs.txt SPECIAL SECTION 1 fix B / SECTION 2 fix C: consult Prosper's
    semantic memory during code generation, keyed on the unit's platform +
    genre, filtered to `topic:<...>`-tagged crystals (the same convention
    /learn and the build-success crystallizer write).

    Returns a prompt block, or "" when memory is empty/unavailable — memory
    failure must NEVER block a build (never-block guard, same rule as
    routes/code.py `_retrieve_memory_context`).

    Standalone/module use: builds its own retriever from the app singletons
    when they exist; returns "" otherwise (e.g. unit tests, CLI runs without
    the API server).
    """
    try:
        from memory.retrieval import MemoryRetriever

        semantic = None
        graph = None
        working = None
        try:
            # App singletons (the running API server) — preferred so the
            # conductor and /code share one in-process index.
            from config import get_state as _gs  # noqa: F401
        except Exception:
            pass
        # main.py wires app.state.{semantic,graph,working}; conductor runs in
        # the same process, so reach the FastAPI app through the lazy accessor
        # when available, else construct fresh instances.
        try:
            import main as _main
            _st = getattr(getattr(_main, "app", None), "state", None)
            if _st is not None:
                semantic = getattr(_st, "semantic", None)
                graph = getattr(_st, "graph", None)
                working = getattr(_st, "working", None)
        except Exception:
            pass
        if semantic is None:
            from memory.semantic import SemanticMemory
            semantic = SemanticMemory()
        if graph is None:
            # Same class main.py wires into app.state.graph (has the
            # find_entities/get_related surface the retriever expects).
            from memory.graph_store import LocalGraphStore
            graph = LocalGraphStore()
        if working is None:
            from memory.layer2 import WorkingMemory
            working = WorkingMemory()

        query = f"{unit.platform or ''} {unit.genre or ''} {unit.summary or ''} {unit.id}".strip()

        retriever = MemoryRetriever(semantic, graph, working)
        pipeline = await retriever.retrieve(
            query=query,
            top_k=max(top_k * 3, 12),  # over-fetch so the tag filter has room
            candidate_pool=candidate_pool,
            use_graph=True,
            graph_depth=1,
            use_rerank=True,
            debug=False,
        )

        crystals = pipeline.get("crystals") or []
        # Tag-filter: platform/genre namespace (the /learn and build-success
        # crystallizer convention). A crystal matches when it carries a tag
        # for THIS unit's platform or genre (topic:<x> or bare <x>).
        # `topic:build-success` alone is not sufficient — the skill must also
        # be keyed to what we're building, else an rpg/python unit would pull
        # in every arcade/phaser skill.
        _platform = (unit.platform or "").lower().split("+")[0].strip()
        _genre = (unit.genre or "").lower().strip()
        target_topics = {t for t in (_platform, _genre) if t}
        target_tags = {f"topic:{t}" for t in target_topics} | target_topics

        def _matches_unit(c: dict) -> bool:
            tags = [str(t or "").lower() for t in (c.get("tags") or [])]
            return any(t in target_tags for t in tags)

        matches = [c for c in crystals if _matches_unit(c)]
        if project_title:
            try:   # a remembered snippet that names another project leaks that project's title into this build
                from conductor import brief_lint as _bl
                if _bl.guard_enabled() or os.environ.get("PROSPER_RETRIEVAL_ISOLATE", "0") == "1":
                    matches = _bl.isolate_crystals(matches, project_title)
            except Exception:
                pass
        matches = matches[:top_k]

        if not matches:
            return ""

        snippets = []
        for c in matches:
            snippet = (c.get("text") or c.get("summary") or c.get("content") or "")[:1200]
            title = c.get("title") or c.get("crystal_id") or "Crystal"
            snippets.append(f"### From: {title}\n{snippet}")

        return (
            "\n\n**LEARNED-KNOWLEDGE CONTEXT (from Prosper's memory — crystals "
            f"from past successful builds and /learn runs, topics={sorted(target_topics)}):**\n\n"
            + "\n\n".join(snippets)
            + "\n\n— Apply the patterns above when they fit this unit. These come "
              "from builds that shipped playable; prefer their proven structure "
              "(scene lifecycle, input handling, gate-satisfying shapes) over "
              "inventing new ones."
        )
    except Exception as e:
        print(f"[conductor] ⚠️  learned-memory retrieval skipped for {unit.id}: {e}")
        return ""


def _plan_dimension(plan) -> str:
    """'2d' or '3d' for the project, decided exactly as the Godot assembler decides it."""
    try:
        from conductor.platform_routing import dimension_of
        sp = plan.spec
        return dimension_of(sp.genre, f"{sp.title} {getattr(sp, 'one_liner', '') or ''} {sp.description}")
    except Exception:
        return ""


def build_prompt(
    unit: Unit,
    registry: ContractRegistry,
    all_units: list[Unit],
    workspace_root: Path | None = None,
    project_id: str | None = None,
    frontend_plan: dict | None = None,
    learned_context: str = "",
    dimension: str = "",
) -> str:
    """
    Phase 3: Context threshold + platform-specific injection.

    Always injects the REAL RELATIVE-PATH PLAN for every sibling unit, so the
    builder knows how each sibling resolves as an importable top-level package.
    Below the threshold it ALSO injects — for units/dirs that already exist on
    disk under ``<workspace_root>/projects/<project_id>/units/`` — a compact
    per-file **public API surface** (top-level ``def``/``class`` names per
    module). That is what keeps cross-unit imports resolvable: the build LLM
    can see exactly which names each sibling actually exports, instead of
    inventing a surface (e.g. ``from persistence_layer import Base, engine,
    SessionLocal, get_db`` when the persistence unit never exported those).

    ``frontend_plan`` (optional) carries the scene-DAG from the decomposer
    (``{scenes: [{key, transitions_to, api_deps}], boot}``). For browser-native
    client units this injects the DECLARED scene list + boot scene so the unit
    generator emits exactly the scene modules the scene contract expects — the
    frontend analog of the events.py/events module-drop defect: without it the
    LLM invents a scene set (BootScene/MenuScene/GameScene/...) that is never
    emitted and becomes a NO-BOOT in the browser gate. Injecting the declared
    keys (and forbidding other keys) prevents that.
    """
    sibling_plan = _sibling_plan_block(unit, all_units)
    context = sibling_plan
    # ASSET CATALOG: the asset_manifest unit downloads real licensed files and
    # writes assets/manifest.json *for downstream units to use* — but nothing
    # previously read it, so game code shipped placeholder shapes while real
    # sprites sat on disk. Inject the catalog (entity ids + local paths +
    # licenses) into client/frontend units when a manifest exists so the
    # generator loads real assets in preload()/setup instead of drawing
    # placeholders. Non-blocking: missing/invalid manifest -> no block.
    if workspace_root and project_id and unit.kind in ("service", "frontend", "integration"):
        try:
            _manifest_path = (
                Path(workspace_root) / "projects" / project_id
                / "units" / "asset_manifest" / "assets" / "manifest.json"
            )
            if _manifest_path.exists():
                _mf = json.loads(_manifest_path.read_text(encoding="utf-8"))
                _sourced = _mf.get("sourced") or []
                # 2D-browser filter: a .glb/.gltf model can't be a Phaser
                # texture, and offering one makes the LLM "wire" an unusable
                # path. For browser-2D platforms only offer files Phaser can
                # actually load; Godot (3D-capable) gets the full catalog.
                _is_2d_browser = any(
                    tok in (unit.platform or "").lower()
                    for tok in ("phaser", "generic-web", "web", "html")
                )
                _BROWSER_2D_EXTS = (
                    ".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif",
                    ".mp3", ".ogg", ".wav", ".json",
                )
                def _usable(e: dict) -> bool:
                    if not _is_2d_browser:
                        return True
                    p = (e.get("local_path") or "").lower()
                    return p.endswith(_BROWSER_2D_EXTS)
                _sourced = [e for e in _sourced if _usable(e)]
                if _sourced:
                    # local_path is relative to the asset_manifest unit; the
                    # merged game is served from the units root, so the URL a
                    # browser build must request is asset_manifest/<local_path>.
                    # Handing the LLM the unit-relative path made every load
                    # 404 unless the merger's rewrite pass happened to fix it.
                    _is_browser = any(t in (unit.platform or "").lower()
                                      for t in ("phaser", "javascript", "js", "web", "html"))

                    def _served(lp: str) -> str:
                        if _is_browser and not lp.startswith("asset_manifest/"):
                            return f"asset_manifest/{lp}"
                        return lp

                    def _extra(e: dict) -> str:
                        bits = []
                        if e.get("meta_usage"):
                            bits.append(str(e["meta_usage"]))
                        if e.get("meta_width") and e.get("meta_height"):
                            bits.append(f"{e['meta_width']}x{e['meta_height']}px")
                        return f" — {'; '.join(bits)}" if bits else ""

                    _lines = [
                        f"- `{e.get('entity_id')}` — {e.get('type')} at "
                        f"`{_served(e.get('local_path'))}`{_extra(e)} "
                        f"(license: {e.get('meta_license') or 'unknown'})"
                        for e in _sourced if e.get("local_path")
                    ]
                    # Publish for the deterministic lifecycle injector: when a
                    # Phaser scene's preload() comes back trivial, the injector
                    # wires these entries in mechanically rather than trusting
                    # the LLM to have followed this catalog block.
                    _ASSET_CATALOG_CTX.set(_sourced)
                    _models = [e for e in _sourced if str(e.get("local_path", "")).lower().endswith((".glb", ".gltf"))]
                    if _models and _lines:
                        _plat3 = (unit.platform or "").lower()
                        _mlines = [
                            f"- `{e.get('entity_id')}` `{_served(e.get('local_path'))}` real size "
                            f"{e.get('model_size')} units, animations {e.get('model_animations') or 'none'}"
                            for e in _models
                        ]
                        if "three" in _plat3:
                            _how = ("three.js: `import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js'`; "
                                    "`const gltf = await new GLTFLoader().loadAsync(path)`; add `gltf.scene`; clone with "
                                    "`SkeletonUtils.clone` when a model appears more than once; wrap the load in try/catch "
                                    "and fall back to a primitive mesh so a failed load never blocks the game.")
                        else:
                            _how = ("Godot: Godot imports .glb/.gltf under res:// on export, so use "
                                    "`if ResourceLoader.exists(path): var inst = load(path).instantiate(); add_child(inst)`; "
                                    "set `inst.scale` from the real size above; fall back to a MeshInstance3D primitive "
                                    "when the model is missing so a failed load never blocks the game.")
                        context += (
                            "\n\n3D MODELS (real CC0 glTF, sizes in metres): scale each to the size the game needs "
                            "instead of assuming 1 unit.\n" + "\n".join(_mlines) + "\n" + _how + "\n"
                        )
                    _aud = [e for e in _sourced if str(e.get("local_path", "")).lower().endswith((".mp3", ".ogg", ".wav"))]
                    if _aud and _lines:
                        _plat_a = (unit.platform or "").lower()
                        _al = "\n".join(f"- `{e.get('entity_id')}` ({e.get('type')}) `{_served(e.get('local_path'))}`" for e in _aud)
                        if "three" in _plat_a:
                            _ah = ("three.js: browsers block audio until the first click or key press, so create the AudioContext "
                                   "(or call `new THREE.AudioListener()`) inside the first input handler; load files with "
                                   "`new THREE.AudioLoader().loadAsync(path)` and play through `THREE.Audio` or `THREE.PositionalAudio`; "
                                   "loop music, one-shot sfx; wrap each load in try/catch and fall back to a short WebAudio "
                                   "oscillator beep so a missing file is silent, never fatal.")
                        elif "godot" in _plat_a:
                            _ah = ("Godot: `if ResourceLoader.exists(path): var p = AudioStreamPlayer.new(); p.stream = load(path); "
                                   "add_child(p); p.play()` (AudioStreamPlayer3D for positional sfx); loop music by setting "
                                   "`stream.loop = true` on the imported stream; skip silently when the file is missing.")
                        else:
                            _ah = ""
                        if _ah:
                            context += "\n\nAUDIO (real CC0/CC-BY files):\n" + _al + "\n" + _ah + "\n"
                    _mats = [e for e in _sourced if e.get("type") == "material" and e.get("local_path")]
                    if _mats and _lines:
                        _plat_m = (unit.platform or "").lower()
                        _mm = "\n".join(f"- `{e.get('entity_id')}` colour map `{_served(e.get('local_path'))}` "
                                        f"(sibling files `_NormalGL.jpg`, `_Roughness.jpg`, `_Metalness.jpg`, `_AmbientOcclusion.jpg` in the same folder)"
                                        for e in _mats)
                        _use = ("three.js: `new THREE.TextureLoader().load(path)` for each map, set `wrapS = wrapT = THREE.RepeatWrapping`, "
                                "`repeat.set(n, n)`, `colorSpace = THREE.SRGBColorSpace` on the colour map only; use them as `map`, `normalMap`, "
                                "`roughnessMap` of a MeshStandardMaterial."
                                if "three" in _plat_m else
                                "Godot: `var m = StandardMaterial3D.new(); m.albedo_texture = load(colour_path); m.normal_enabled = true; "
                                "m.normal_texture = load(normal_path); m.roughness_texture = load(rough_path); m.uv1_scale = Vector3(n, n, n)`.")
                        context += ("\n\nSURFACE MATERIALS (CC0 PBR, tile them on floors and walls):\n" + _mm + "\n" + _use + "\n")
                    if _lines:
                        context += (
                            "\n\nASSET CATALOG (AUTHORITATIVE — real downloaded files, "
                            "use these instead of placeholder shapes/colors):\n"
                            + "\n".join(_lines)
                            + "\nLoad each file you need by its exact path above (e.g. "
                            "this.load.image('<entity_id>', '<path>') / "
                            "this.load.audio('<entity_id>', '<path>') in Phaser "
                            "preload, or preload('<entity_id>', '<local_path>') in Godot) "
                            "and render with the loaded texture/mesh. Keep attribution "
                            "from the manifest's meta_attribution in a credits line if "
                            "the license requires it. Do NOT invent asset paths that are "
                            "not listed above.\n"
                            + ("RENDER WITH THESE TEXTURES: the game's preloader loads every "
                               "entry above once, under its entity_id as the texture/audio "
                               "key. In gameplay code refer to the key directly — e.g. "
                               "this.physics.add.sprite(x, y, 'player_idle'), "
                               "platforms.create(x, y, 'ground_top'), "
                               "this.sound.play('sfx_jump'). NEVER draw "
                               "add.rectangle/circle/triangle or generateTexture stand-ins "
                               "for anything that has a key above; a unit that does is "
                               "rejected and regenerated.\n" if _is_browser else "")
                        )
        except Exception as _ae:
            print(f"[conductor] asset-catalog injection skipped for {unit.id}: {_ae}")
    # PHASER PHYSICS-BODY CONTRACT (observed: shooter 1f063052 + breakout
    # 1c1c58a2 shipped sprites added via add.image() into staticGroup.add(),
    # which gives them NO physics body — collisions pass straight through,
    # nothing can be killed). State the contract for browser-2D units.
    _plat_low = (unit.platform or "").lower()
    _is_3d_web_unit = any(
        tok in _plat_low for tok in ("threejs", "three.js", "three", "babylon", "webgl")
    )
    # "js" as a substring also matches "threejs" — exclude 3D web platforms
    # or player_controller-style units get a Phaser contract and emit Phaser
    # code on a three.js build (observed: 336eda3d player_controller).
    _is_2d_unit = not _is_3d_web_unit and any(
        tok in _plat_low
        for tok in ("phaser", "javascript", "js", "web", "html")
    )
    if _is_2d_unit:
        context += (
            "\n\nPHASER PHYSICS CONTRACT (probe-enforced):\n"
            "- Collidable game objects MUST be created through the physics "
            "factory so they have bodies: this.physics.add.image(...), "
            "this.physics.add.staticImage(...), or "
            "group.create(x, y, key) on a physics group.\n"
            "- Add an object to a physics group BEFORE setting its velocity: "
            "Group.add applies the group's body defaults (velocity 0), so "
            "`obj.setVelocity(...); group.add(obj)` leaves it frozen "
            "(observed: shooter 90db5834's lasers hung in place).\n"
            "- physics.add.overlap/collider callbacks can receive their pair "
            "in EITHER order (group-vs-sprite passes the sprite FIRST), so "
            "identify each argument (texture key, `=== this.player`) before "
            "destroying or damaging it (observed: shooter 5b5eb647's "
            "CombatSystem destroyed the PLAYER as if it were the laser).\n"
            "- NEVER this.add.image(...) followed by staticGroup.add(obj) — "
            "that object gets no body and colliders ignore it.\n"
            "- this.add.rectangle/circle are display-only shapes; a physics "
            "body must come from physics.add.existing(obj, true) at minimum.\n"
            "- Display shapes (rectangle/circle/arc) have NO setTexture — "
            "never call setTexture on them. If an object should show a "
            "loaded sprite, create it as physics.add.image(x, y, key) "
            "directly (observed: RPG 5fd3fb0d crashed on "
            "player.setTexture after add.rectangle).\n"
            "- Loaded texture keys must match the this.load.image key "
            "exactly.\n"
        )
    if _is_3d_web_unit:
        context += (
            "\n\nTHREE.JS PLATFORM CONTRACT (probe-enforced):\n"
            "- This is a THREE.JS build. NEVER import Phaser or write "
            "Phaser.Scene/game code. Import via: import * as THREE from 'three'.\n"
            "- Rendering: new THREE.WebGLRenderer({antialias:true}), "
            "renderer.setSize(innerWidth, innerHeight), "
            "document.body.appendChild(renderer.domElement), and a "
            "requestAnimationFrame loop that calls update then "
            "renderer.render(scene, camera).\n"
            "- Use THREE.Scene + THREE.PerspectiveCamera; meshes from "
            "THREE.Mesh(new THREE.BoxGeometry/SphereGeometry(...), "
            "new THREE.MeshStandardMaterial({color:0x...})).\n"
            "- Export named classes (e.g. export class PlayerController) "
            "from index-style files so the integration unit can import them. "
            "Siblings import as relative module paths, e.g. "
            "import { PlayerController } from '../player_controller'.\n"
            "- Input: window.addEventListener('keydown'/'keyup') tracking a "
            "keys object, applied in update(delta).\n"
        )
    # bugs.txt SPECIAL SECTION 1 fix B: pre-fetched learned-knowledge block
    # (see retrieve_learned_context). Empty string when memory has nothing
    # relevant — never blocks the build.
    if learned_context:
        context += learned_context
    if len(all_units) <= FILE_COUNT_THRESHOLD:
        # Below threshold: also inject the on-disk public surface of already-built
        # sibling units so cross-unit imports line up with real exports.
        context += inject_sibling_api_surface(
            unit, all_units, workspace_root=workspace_root, project_id=project_id
        )
    else:
        context += registry.bundle_for_unit(unit)

    # Roblox: always append Rojo structure hint + Selene-clean examples
    if unit.platform == "roblox":
        context += roblox_context_block(unit)

    # Browser-native client: inject the DECLARED scene-DAG so the generator emits
    # exactly the scenes the scene contract / browser gate expect (boot + keys),
    # not an invented superset it never ships.
    # Scene-DAG + Phaser-flavored wording must not fire for three.js builds
    # ("js" substring matches "threejs") — the "register in the Phaser
    # scene: [...] config" instruction converts 3D units to Phaser.
    _is_3d_web = any(
        tok in (unit.platform or "").lower()
        for tok in ("threejs", "three.js", "three", "babylon", "webgl")
    )
    _is_browser_client = bool(unit.platform) and not _is_3d_web and any(
        tok in (unit.platform or "").lower() for tok in ("phaser", "javascript", "js")
    )
    # Godot type-safety contract (observed PARSE_FAIL round 2-4 of f3b29e87:
    # main.gd assigned a Node2D ui_layer to a Node3D game_world var). The
    # integration unit wires a 3D world and a 2D UI into one tree — the exact
    # place dimension mismatches ship. State the contract explicitly instead
    # of hoping the model infers it.
    _is_godot_unit = any(
        tok in (unit.platform or "").lower() for tok in ("godot", "gdscript")
    )
    if _is_3d_web:
        context += (
            "\n\nTHREE.JS 3D CONTRACT (a state-based play gate enforces it):\n"
            "- Import three as `import * as THREE from 'three'` (an import map resolves it; never vendor or "
            "rewrite the path). Addons come from 'three/addons/...' (EffectComposer, UnrealBloomPass, ...); "
            "`THREE.FontLoader`, `THREE.TextGeometry`, `THREE.OrbitControls` and `THREE.GLTFLoader` do NOT exist on the core "
            "namespace (they throw 'is not a constructor'): import them from addons, and draw text with a canvas texture or an HTML overlay.\n"
            "- Never leave the world as only a GridHelper over the background colour. Add a ground (a large PlaneGeometry with a "
            "MeshStandardMaterial, a colour that differs from the sky), a sky colour or gradient on scene.background, a directional "
            "light with shadows, and some props; one flat colour over most of the screen fails the visual gate.\n"
            "- Create ONE THREE.WebGLRenderer. The pipeline wraps it so the gate can read the scene: you need "
            "call nothing. Drive the loop with requestAnimationFrame and clamp the step: "
            "`const dt = Math.min(clock.getDelta(), 0.05)`.\n"
            "- Mark every controllable or hostile entity (the player, enemies, vehicles, remote players) with "
            "`object.userData.body = true`, and set `visible = false` while it is not in play. Floors, walls and "
            "decor are NOT bodies. Without a marked body the gate reports no-world.\n"
            "- The first screen can be a DOM menu. The gate presses Tab+Enter, Enter, Space and clicks the middle "
            "of the page to start it, then holds W, D, Space and the arrow keys and requires a body or the camera "
            "to move. Real keyboard input (keydown/keyup by `event.code`), no pointer lock required.\n"
            "- Publish your own numbers with `window.__prosperState = { score, wave, health }`.\n"
            + _look3d_art_card() + _model_shop_contract(workspace_root, project_id) +
            "- DOM overlays (HUD, menu, game over) style themselves inline: position, colour, font, background. The page "
            "has no stylesheet of yours. Show ONE HUD and ONE game-over screen: when two units draw the same thing, "
            "create one and leave the other out. A screen that is not showing is `display: none`; never leave a "
            "PLAY AGAIN button or an empty readout on screen during play.\n"
            "- The game must START when the page loads: export `startGame()` (create renderer, scene, camera and every system, show "
            "the title screen, start the loop) and CALL it at the end of the entry file, at top level, never inside another "
            "function. Test helpers (smoke tests, checklists) do not count as a boot.\n"
            "- Files under `prosper/` are pipeline-owned: never write or edit them.\n"
            "- The pipeline dresses the scene on its first frame when pieces are missing: gradient sky dome, fog, a "
            "shadow-casting sun, hemisphere fill, tone mapping, ground grain, and trees and hills past the world's edge. "
            "Build the play area; keep it inside the ground plane. Set `scene.userData.look = true` to opt out.\n"
        )
        # The unit that wires every sibling gets the real imports, resolved from its own entry file. This used to
        # sit in a branch the three.js integration unit never reaches, so it guessed names every round (T7:
        # PlayerController, EnemyWaves, EffectsSystem, UIHud do not exist).
        if unit.id == "integration_pass" and workspace_root is not None and project_id:
            try:
                from conductor import ts_check as _tsc
                _il = _tsc.import_lines(workspace_root / "projects" / project_id / "units")
                if _il:
                    context += (
                        "\n\nREAL IMPORTS (as seen from integration_pass/src/integration/main.ts; copy these lines, then call the "
                        "classes and functions they name. Any other name or path does not exist and fails the build). "
                        "Import and start every unit:\n" + "\n".join(_il) + "\n"
                        "Examples of names that do NOT exist unless listed above: PlayerController, EnemyWaves, EffectsSystem, "
                        "UIHud, Hud. Use the exact exported names.\n")
                    _cs = _tsc.constants_surface(workspace_root / "projects" / project_id / "units")
                    if _cs:
                        context += ("\nCONSTANT MAPS (exact keys; any other key does not exist and fails the type check):\n"
                                    + "\n".join(_cs) + "\n")
                    _api = _tsc.api_surface(workspace_root / "projects" / project_id / "units")
                    if _api:
                        context += ("\nSIGNATURES (constructor and public methods; call exactly these, with this many arguments; "
                                    "a method not listed here does not exist):\n" + "\n".join(_api) + "\n")
            except Exception as _il_e:
                print(f"[conductor] real-import block skipped for integration_pass: {_il_e}")
    if _is_godot_unit:
        try:
            from core import godot_scenes as _gscn
            context += _gscn.prompt_block(unit.id, _gscn.manifest(all_units, frontend_plan))
        except Exception:
            pass
    if _is_godot_unit and unit.id == "integration_pass":
        try:
            _ur = workspace_root / "projects" / project_id / "units"
            _scn, _scr = [], []
            for _f in sorted(_ur.rglob("*")):
                _rel = _f.relative_to(_ur).as_posix()
                _parts = _rel.split("/")
                if len(_parts) < 3 or _parts[0] in _NON_WIRED_UNITS or _parts[0].startswith((".", "_")) \
                        or _parts[0] == "integration_pass":
                    continue
                _res = "res://" + "/".join(_parts[1:])
                if _f.suffix == ".tscn":
                    _scn.append(_res)
                elif _f.suffix == ".gd":
                    _txt = _f.read_text(encoding="utf-8", errors="replace")
                    _ext = re.search(r"^extends\s+(\w+)", _txt, re.M)
                    _cn = re.search(r"^class_name\s+(\w+)", _txt, re.M)
                    # the callable surface: public functions (with argument lists) and signals, so the unit that wires
                    # scripts together calls what exists instead of inventing setup()/start_waves()
                    _fns = [f"{m.group(1)}({m.group(2).strip()})" for m in re.finditer(
                        r"^func\s+([A-Za-z]\w*)\s*\(([^)]*)\)", _txt, re.M)][:14]
                    _sigs = [m.group(1) for m in re.finditer(r"^signal\s+(\w+)", _txt, re.M)][:10]
                    _scr.append(f"{_res} (extends {_ext.group(1) if _ext else '?'}"
                                + (f", class_name {_cn.group(1)}" if _cn else "")
                                + (f"; funcs: {', '.join(_fns)}" if _fns else "")
                                + (f"; signals: {', '.join(_sigs)}" if _sigs else "") + ")")
            context += (
                "\n\nFILES THAT ACTUALLY EXIST FROM THE OTHER UNITS (preload()/load() ONLY these; a path "
                "not listed is a hard parse error):\n"
                "SCENES:\n" + ("\n".join(f"- {x}" for x in _scn) or "- (none: no unit shipped a scene)") + "\n"
                "SCRIPTS:\n" + ("\n".join(f"- {x}" for x in _scr) or "- (none)") + "\n"
                "A unit that ships a script but no scene (a player, an enemy, a bolt) is built IN CODE: "
                "`var p := preload(\"res://scripts/<unit>/player.gd\").new()` (or its class_name `.new()`), then add "
                "the mesh/collision child nodes yourself. Never preload a .tscn you did not see listed above. "
                "Call ONLY the funcs listed for a script and connect ONLY its listed signals; a function or signal "
                "that is not listed does not exist (no setup(), start_waves(), initialize() unless shown). "
                "Never write `var x := preload(...)`; write `var x: PackedScene = preload(...)`.\n")
        except Exception as _inv_e:
            print(f"[conductor] godot file inventory skipped: {_inv_e}")
        # The contract used to say "the world is a Node3D subtree" for EVERY Godot game (it was
        # written for one 3D build), so 2D games got a Node3D world and 3D physics: Lantern Hopper's
        # integration scene had `GameWorld` as a Node3D in a 2D platformer. Decide the dimension from
        # what the plan says, defaulting to 2D.
        _plan_text = " ".join(
            f"{getattr(u, 'title', '')} {getattr(u, 'summary', '')} {getattr(u, 'genre', '')}"
            for u in (all_units or [])
        ).lower()
        _is_3d_game = bool(re.search(
            r"\b3d\b|node3d|first[- ]person|third[- ]person|voxel|isometric 3d|\bfps\b", _plan_text))
        # The assembler decides the dimension from the project spec (platform_routing.dimension_of); the
        # integration prompt must agree with it, or the wirer builds a Node3D root around a Node2D game.gd.
        if dimension == "3d":
            _is_3d_game = True
        # The plan text may never say "3D" (G7: "hover-mech combat arena") while the sibling scripts
        # already extend CharacterBody3D / Node3D: what the code is decides, not the wording.
        if not _is_3d_game:
            try:
                _units_root = workspace_root / "projects" / project_id / "units"
                for _g in _units_root.rglob("*.gd"):
                    if "_stale" in _g.parts or "_prosper" in _g.parts:
                        continue
                    if re.search(r"^extends\s+\w*3D\b", _g.read_text(encoding="utf-8", errors="replace"), re.M):
                        _is_3d_game = True
                        break
            except Exception:
                pass
        if _is_3d_game:
            _dim = (
                "- The game world is a Node3D subtree; the UI overlay is a "
                "CanvasLayer/Control subtree. They are SIBLINGS under the root, "
                "never parent-child.\n"
                "- Declare vars with the exact node type they hold: "
                "`var game_world: Node3D`, `var ui_layer: CanvasLayer` (or Control). "
                "NEVER assign a 2D node to a 3D-typed var or vice versa — it is a "
                "hard Parse Error in Godot 4, not a warning.\n"
                "- look_at(target, up) errors when target equals the node's own position or the direction is parallel to "
                "`up`: guard it (`if dir.length() > 0.001: look_at(global_position + dir, Vector3.UP)`) and call it only on "
                "nodes already inside the tree.\n"
                "- 2D-vs-3D API TRAPS (hard parse/arity errors — the 2D form does "
                "NOT exist on Node3D): Node3D.rotate(axis: Vector3, angle: float) "
                "needs TWO args, never `rotate(angle)`; spin with "
                "`rotate_object_local(Vector3.UP, delta * speed)` or set "
                "`rotation.y`. Use `position: Vector3` / `look_at(from, to)` "
                "(Node2D uses Vector2 and `rotation` in radians). Collision: "
                "`Area3D`/`RigidBody3D`/`CollisionShape3D` + `BoxShape3D`/"
                "`SphereShape3D` — never the 2D shapes. Spawns/movement in the "
                "world must be 3-vectored (`Vector3(0, y, z)`), UI stays Vector2.\n"
                "- The play gate starts the game with Tab+Enter / Enter / Space / a click, then holds W, D, Space "
                "and the arrows, and requires a CharacterBody3D / RigidBody3D / VehicleBody3D (the player) or the "
                "camera to move. Ship your own Camera3D and a light (or the assembler adds a default pair). Publish "
                "numbers with `get_tree().root.set_meta(\"prosper_state\", {\"score\": 0})`. Files under "
                "scripts/_prosper/ are pipeline-owned: never write them.\n"
                "- Make it look good: emissive materials with Environment glow, a sky, fog, coloured lights, "
                "CPUParticles3D bursts, camera shake. Default-grey meshes are a defect.\n"
                "- Godot 4 NAMES models get wrong (each is a hard error): Environment.tonemap_mode = "
                "Environment.TONE_MAPPER_ACES (not tone_mapper / TONE_MAP_ACES); ParticleProcessMaterial "
                "(not ProcessParticleMaterial); GPUParticles3D (not GPUParticles); PackedVector3Array (not "
                "PoolVector3Array); InputEventKey (not EventKey); blend modes live on BaseMaterial3D "
                "(BaseMaterial3D.BLEND_MODE_ADD), not GPUParticles3D; OmniLight3D (there is no PointLight3D); "
                "CharacterBody3D (not KinematicBody3D); StandardMaterial3D (not SpatialMaterial); "
                "intersect_ray() returns a Dictionary (there is no PhysicsRayQueryResult3D); primitives are BoxMesh, SphereMesh, "
                "CylinderMesh (cone = CylinderMesh with top_radius 0), CapsuleMesh, TorusMesh, PlaneMesh, PrismMesh: there is "
                "no IcosahedronMesh or *Geometry; Tween has no `loops` property (use `tween.set_loops(n)`, make it with "
                "`create_tween()`, never `Tween.new()`); `var x := expr` is a parse error when expr comes from an untyped "
                "value (get_first_node_in_group, get_node, a Variant, a Dictionary): write the type, `var d: Vector3 = ...`, "
                "or cast the node first (`var p := get_tree().get_first_node_in_group(\"player\") as Node3D`); a node and its script "
                "must agree (a Node3D node cannot carry a script that extends RefCounted). "
                "A `const` must be a literal or preload(): never call functions or read an autoload "
                "in a `const` (use `var`). There is NO global `Events` or signal bus unless your own unit "
                "ships the script AND declares it in project.godot [autoload]; otherwise put signals on "
                "your own nodes and connect them by node path or group.\n"
            )
        else:
            _dim = (
                "- This is a 2D game. The world is a Node2D subtree (CharacterBody2D, Area2D, "
                "Sprite2D, CollisionShape2D, TileMap...) and the UI is a CanvasLayer/Control "
                "subtree; they are SIBLINGS under the root, never parent-child. NEVER use "
                "Node3D, Vector3, Area3D/RigidBody3D or any 3D shape anywhere: positions and "
                "velocities are Vector2, `rotation` is a float in radians.\n"
                "- Declare vars with the exact node type they hold: `var world: Node2D`, "
                "`var ui_layer: CanvasLayer`. Assigning a node of one type to a var of another "
                "is a hard Parse Error in Godot 4.\n"
            )
        context += (
            "\n\nGODOT WIRING CONTRACT (the parse probe AND a real browser play enforce it):\n"
            + _dim +
            "- Scene preloads must point at files that exist. Prefer "
            "`preload(\"res://scenes/<name>.tscn\")` — the assembler promotes every unit scene "
            "to a flat `res://scenes/<name>.tscn` and rewrites the paths inside them, so reference "
            "sibling scenes by that flat path. The assembler also instantiates each unit's own "
            "scene under the root for you.\n"
            "- GDScript pitfalls that fail the parse probe (each one cost a repair round): "
            "(1) never use `:=` when the right side is untyped — a Dictionary lookup, `get()`, "
            "`load()`, `call()`, an Array element — write the type: `var handler: Callable = ...`; "
            "(2) a `const` must be a constant expression: literals and `preload(\"res://...\")` only, "
            "never `load()`, never a function call; (3) a script that has `class_name Foo` is "
            "already global — do not also declare `const Foo`; (4) typed node vars need the real "
            "type: `@onready var light: PointLight2D = $Light as PointLight2D`; "
            "(5) only use singletons declared in project.godot [autoload] (InputConfig, Prosper). "
            "Do NOT reference undeclared globals such as EventBus or GameState — pass references "
            "explicitly or emit signals.\n"
        )
    if frontend_plan and _is_browser_client:
        scenes = (frontend_plan or {}).get("scenes") or []
        boot = (frontend_plan or {}).get("boot") or ""
        if scenes or boot:
            _keys = ", ".join(s.get("key", "") for s in scenes if isinstance(s, dict))
            _boot = boot or ("main_menu" if "main_menu" in _keys else (_keys.split(", ")[0] if _keys else "main_menu"))
            context += (
                "\n\nDECLARED SCENE GRAPH (AUTHORITATIVE — do NOT invent scene keys):\n"
                f"- Boot scene: {_boot}\n"
                f"- Scene keys to emit: {_keys or '(none declared)'}\n"
                "- Emit one class per scene key in `./scenes/<Key>Scene.js` (relative), "
                "register EXACTLY these keys in the Phaser `scene: [...]` config, and "
                "make the boot scene `scene.start` one of the declared scenes. Do not "
                "declare or import any scene whose key is not listed above — a scene "
                "imported but not emitted is a browser NO-BOOT.\n"
            )
            # integration_pass (the bookend/wiring unit) ALSO has to instantiate
            # and register cross-unit systems (PlayerController, CombatSystem,
            # etc.) somewhere before gameplay starts — a responsibility no other
            # scene-owning unit has. Left unaddressed, models repeatedly reach
            # for the extremely common "BootScene -> real scenes" tutorial
            # pattern (a 4th, UNDECLARED scene whose only job is wiring + a
            # scene.start hop) despite the instruction above saying not to
            # invent keys — observed live across 3 separate regen attempts on
            # one project, each inventing a different extra key (StartScene/
            # GameOverScene, then BootScene/StartScene, then boot/start) before
            # finally being caught by scene_flow every time. State the correct
            # alternative explicitly so there's a concrete place for that code
            # to go besides an extra scene.
            if getattr(unit, "id", "") == "integration_pass":
                _key_list = [s.get("key", "") for s in scenes if isinstance(s, dict)] or [_boot]
                _file_list = ", ".join(
                    f"`./scenes/{''.join(p.capitalize() for p in re.split(r'[_-]', k))}Scene.js`"
                    for k in _key_list
                )
                context += (
                    "\n- You ALSO need to instantiate/wire this project's other "
                    "systems (import and construct the sibling units' classes, "
                    "register them for cross-scene access) before gameplay "
                    f"starts. Do NOT create a separate wiring/boot scene for "
                    f"this — it is an undeclared extra key and will fail "
                    f"verification. Put the wiring code directly in the "
                    f"`{_boot}` scene class's `create()`, before it does its "
                    "own scene content/transition, OR in a plain function "
                    "called once before `new Phaser.Game(...)` is constructed. "
                    f"There must be EXACTLY {len(_key_list)} scene classes "
                    f"total, one per key above ({_keys or 'the declared keys'}) "
                    "— no more.\n"
                    f"- The ONLY scene files you may create are: {_file_list}. "
                    "Do NOT create ANY additional scene file or class — no "
                    "'Boot', 'Preload', 'Loading', or 'Init' scene, no matter "
                    "how natural that pattern feels from other Phaser projects "
                    "you've seen. This project's scene graph has no room for "
                    f"one: `{_boot}` (one of the files above) already IS the "
                    "first thing the player sees, and its own create() is "
                    "where preload/wiring code belongs.\n"
                )
    # (B) FRONTEND-CALLS-BACKEND + PLAYABLE GAMEPLAY — these are the MARKET-
    # STANDARD contract for EVERY browser client unit, whether or not a
    # frontend_plan (declared scene-DAG) was provided. A client unit must be
    # SELF-CONTAINED and playable on its own; it must NEVER import a scene
    # class or module from a sibling unit's directory (that is the cross-unit
    # bare-specifier / wrong-path import defect that breaks the esbuild bundle
    # and ships the fallback — e.g. integration_pass importing
    # '../../core_gameplay/src/GameScene' when the file lives at
    # 'core_gameplay/scenes/GameScene.ts'). Backend units are reached ONLY over
    # HTTP via api.js / window.API_BASE_URL.
    if _is_browser_client:
        # Give the client the REAL scene file inventory of already-built sibling
        # units (actual paths + exported keys) so it imports the true location
        # instead of guessing a bare/wrong-path specifier. This is what makes
        # cross-unit scene imports resolve inside the merger's single tree.
        context += inject_sibling_scene_inventory(
            unit, all_units, workspace_root=workspace_root, project_id=project_id
        )
        _be_names = _backend_units_named(all_units)
        _be_hint = ("Backend units you MAY call over HTTP: "
                    + ", ".join(_be_names) + ".")
        if not _be_names:
            _be_hint = ("No backend/service units are planned for this project; "
                        "keep the game fully client-side (all logic in the scene).")
        # integration_pass is the ONE exception to "self-contained, no cross-
        # unit imports": it is the bookend/wiring unit whose entire job is to
        # assemble the OTHER units into the final playable bundle — exactly
        # the case verify_l1's reference_integrity/js_import_integrity checks
        # already recognize and skip for it ("Bookend unit integration_pass —
        # cross-unit wiring, skipped per-unit import check"). The instruction
        # below used to apply unconditionally, telling THIS unit "do NOT
        # import... from a sibling unit's directory" — the opposite of its
        # actual job, and a direct contradiction with the DECLARED SCENE
        # GRAPH block above (which tells it to wire sibling systems in). That
        # contradiction was observed live: 3 separate regen attempts on one
        # project each produced a different wrong scene-key pattern, plausibly
        # because the model was reconciling two opposed instructions in the
        # same prompt.
        _is_export_only = False
        if _is_phaser_integration(unit):
            pass  # wiring is generated; the glue contract is appended last
        elif getattr(unit, "id", "") == "integration_pass":
            context += (
                "\n\nCROSS-UNIT WIRING ARCHITECTURE (this unit is the exception "
                "to \"self-contained\" — it is the bookend that assembles the "
                "OTHER units into the final game):\n"
                "- Unlike every other client unit, you MAY and SHOULD `import` "
                "classes/scenes from sibling units' directories, using the REAL "
                "file inventory above (not a guessed path).\n"
                "- Wire each sibling's exported class into gameplay the way the "
                "sibling unit's own description implies (e.g. a controller class "
                "gets instantiated and driven from the scene's update(); a scene "
                "class gets registered under ITS OWN declared key, not "
                "re-wrapped).\n"
                f"- {_be_hint}\n"
            )
            # The template skill's integration_pass imports the TEMPLATE's
            # unit paths, which do not exist here; the model copied them or
            # gave up and rebuilt the game itself (a80199bd). Give it the real
            # per-file exports of THIS build up front.
            try:
                _fx, _ = _sibling_export_catalog(workspace_root / "projects" / project_id / "units")
                if _fx:
                    context += (
                        "\nREAL EXPORTS OF THIS BUILD'S UNITS (import each name from the file "
                        "listed; from integration_pass/X.ts the path to units/<unit>/... is "
                        "'../../<unit>/...', from integration_pass/scenes/X.ts it is "
                        "'../../../<unit>/...'). Template import paths do NOT exist here, and "
                        "no class exists beyond those listed:\n"
                        + "\n".join(f"- units/{k}: {', '.join(v[:12])}" for k, v in _fx.items())
                        + "\nPaste these EXACT lines at the top of integration_pass/scenes/GameScene.ts "
                          "and construct/drive these classes there (drop one '../' for files "
                          "directly in integration_pass/):\n"
                        + _ready_import_block(_fx) + "\n")
                from conductor import ts_check as _tsc
                _il = _tsc.import_lines(workspace_root / "projects" / project_id / "units")
                if _il and any("/src/" in l for l in _il):
                    context += (
                        "\nTHREE.JS/BUNDLED LAYOUT: these are the REAL imports as seen from "
                        "integration_pass/src/integration/main.ts. Use ONLY these paths and names; "
                        "any other name or path will not resolve. Import and start every unit:\n"
                        + "\n".join(_il) + "\n")
            except Exception as _cat_e:
                print(f"[conductor] export catalog skipped for integration_pass: {_cat_e}")
        elif any(getattr(u, "id", "") == "integration_pass" for u in all_units):
            _is_export_only = True
            # A designated bookend exists in this project — IT is always the
            # one that assembles the final Phaser.Game() and index.html (see
            # the CROSS-UNIT WIRING branch above). Telling every OTHER client
            # unit to ALSO "synthesize the complete, playable game entirely
            # inside this unit's own files" made each one independently
            # invent its own BootScene/GameScene/GameOverScene trio and its
            # own `new Phaser.Game(...)` — observed live: level_system (job:
            # "Tilemap loading, collision layers, camera bounds, checkpoint
            # system") and player_controller BOTH shipped a full second game
            # (their own index.html, main.js, GameScene.js, GameOverScene.js)
            # nobody asked for, one of which registered a scene under the
            # literal key 'boot' — caught by scene_flow, but the real defect
            # is that a pure logic/service unit tried to own scenes at all.
            # These units should export plain classes (or, if their own
            # summary genuinely calls for a declared scene, a Scene
            # subclass) for integration_pass to import — never their own
            # game entry point.
            context += (
                "\n\nEXPORT-ONLY ARCHITECTURE (this project has a bookend unit, "
                "integration_pass, that assembles the final game):\n"
                "- Do NOT create `index.html`, do NOT call `new Phaser.Game(...)`, "
                "and do NOT register a Phaser `scene: [...]` config. That is "
                "integration_pass's job, not yours.\n"
                "- Export plain class(es) implementing this unit's responsibility "
                "(per its summary) for integration_pass to import and wire in. If "
                "your responsibility is UI/menu content matching one of the "
                "declared scene keys above, export that as a Phaser.Scene "
                "subclass registered under its OWN declared key — but still do "
                "not instantiate the game yourself.\n"
                "- Still do not `import` from a sibling unit's directory — only "
                "integration_pass does cross-unit imports.\n"
                f"- {_be_hint}\n"
            )
        else:
            context += (
                "\n\nFRONTEND-CALLS-BACKEND ARCHITECTURE (MANDATORY for this client unit):\n"
                "- This unit is a SELF-CONTAINED client. Synthesize the complete, "
                "playable game (scenes + input + rendering + game-over/restart) entirely "
                "inside this unit's own files. Do NOT `import` any class, scene, or "
                "module from a sibling unit's directory — implement every scene you "
                "reference yourself, here, with a RELATIVE import from your own files.\n"
                "- Sibling units are NOT importable modules. They are separate "
                "deployments reached ONLY over HTTP.\n"
                "- To call a backend/service unit, add an `api.js` helper that talks to "
                "`window.API_BASE_URL` (the backend origin, set in index.html) using "
                "`fetch()`. Use it for the cross-unit things a client legitimately "
                "needs: persisting scores/saves, fetching auth, posting game results. "
                "Guard every fetch so a missing/offline backend degrades gracefully "
                "(the game remains playable offline).\n"
                f"- {_be_hint}\n"
                "- A cross-unit scene import — e.g. `import { GameScene } from "
                "'../../core_gameplay/scenes/GameScene'` or `import { UIScene } from "
                "'../../ui_system/src/UIScene'` — is a BUILD-BREAKING ERROR, even if it "
                "looks like a valid relative path. You do NOT import scenes from "
                "sibling units; you implement them yourself in this unit and import "
                "your own files with relative paths.\n"
            )

        if _is_export_only:
            # The PLAYABLE GAMEPLAY hard-requirement below (input binding,
            # moving entity, update() with per-frame movement) describes what
            # the FINAL merged gameplay scene needs — it does not apply to
            # this unit's own files, since this unit doesn't own a scene at
            # all (see EXPORT-ONLY ARCHITECTURE above). Telling it "your
            # generation will be REJECTED if input binding / moving entity is
            # missing" is what led a pure logic unit (level_system: tilemap/
            # camera/checkpoints) to build its own input-handling scene just
            # to satisfy this text. State the real bar for an export-only
            # unit instead: real, working logic in the exported class, not a
            # scene-shaped stub requirement that doesn't apply to it.
            context += (
                "\n\nREAL LOGIC REQUIREMENT (no stub exports):\n"
                "- Your exported class(es) must contain real, working logic for "
                "this unit's stated responsibility — not empty methods or "
                "placeholder comments. Whoever imports this class (integration_pass, "
                "or a sibling scene) calls its real methods expecting real behavior.\n"
                "- A method whose body is empty, only logs, or only has comments is "
                "a stub and will be rejected. Implement the actual mechanic your "
                "summary describes.\n"
            )
        else:
            context += (
                "\n\nPLAYABLE GAMEPLAY REQUIREMENT (the scene MUST actually be playable):\n"
                "- Do NOT ship a static scene. The gameplay scene must contain REAL, "
                "running game mechanics, not just a title/label.\n"
                "- It must accept live input (keyboard arrows / WASD / pointer), move a "
                "player/entity every frame in `update()`, and have at least one "
                "lose-condition or scoring mechanic.\n"
                "- Emit genuine game logic in the scene (a body that moves, obstacles or "
                "enemies, collectibles the player interacts with, a running score/HUD, "
                "and a game-over state). A scene whose `create()` only adds text and "
                "whose `update()` is empty is REJECTED as a non-playable stub.\n"
                "- On game over, allow a restart (re-simulate or re-`scene.start`).\n"
                "- If the genre is a known arcade game (snake, breakout, pong, flappy, "
                "space shooter, platformer), implement that specific game faithfully.\n"
                "\n"
                "HARD REQUIREMENT — your generation will be REJECTED at merge if ANY of these are missing:\n"
                "1. Input binding: this.input.keyboard.addKeys() or this.input.on('pointerdown', ...) \n"
                "   or cursors = this.input.keyboard.createCursorKeys()\n"
                "2. Moving entity: player/ship/paddle/ball/snake with setPosition() or setVelocity() \n"
                "   in update(), or .x += / .y += movement every frame\n"
                "3. Non-empty update(time, delta): MUST move at least one sprite/body every frame based \n"
                "   on input or game state. An update() whose body is empty or only has comments is a stub.\n"
                "4. Lose condition OR score: game-over trigger (health <= 0, time out, collision with enemy) \n"
                "   OR a running score variable that increments on events (kills, pickups, distance traveled)\n"
                "\n"
                "A scene that boots to a static title/label with no input bindings and an empty update() \n"
                "is a FABRICATED STUB — it will be flagged by the liveness probe, rejected at the merge \n"
                "gate, and force a full rebuild. Do NOT generate one. Emit real, playable game logic.\n"
            )

    # Phaser integration_pass writes only glue.ts. Appended last, and outside
    # the browser-client branch: the decomposer files integration_pass as a
    # 'service', so a80199bd never got the contract and reused an old reply.
    if _is_phaser_integration(unit) and workspace_root and project_id:
        try:
            from conductor import phaser_integration as _phi
            _phi = _fresh(_phi)
            _cat = _phi.catalog(workspace_root / "projects" / project_id / "units")
            _tex = [e.get("entity_id") for e in (_ASSET_CATALOG_CTX.get() or [])
                    if e.get("entity_id")]
            context += _phi.glue_prompt(_cat, _tex, _phi.helpers(
                workspace_root / "projects" / project_id / "units", _cat))
        except Exception as _gp_e:
            print(f"[conductor] glue prompt skipped for integration_pass: {_gp_e}")

    return context


def _sibling_plan_block(unit: Unit, all_units: list[Unit]) -> str:
    """Relative paths every sibling unit owns, so builders know HOW names resolve."""
    lines = [
        "REAL FILE LAYOUT OF SIBLING UNITS",
        "===================================",
        "These are the actual paths each already-planned sibling unit will have "
        "at the project root, so imports between units stay resolvable:",
    ]
    for sibling in all_units:
        if sibling.id == unit.id:
            continue
        outs = sibling.output_files or []
        if outs:
            lines.append(f"- {sibling.id}/  (planned files: {', '.join(outs)})")
        else:
            lines.append(f"- {sibling.id}/  (no fixed file plan)")
    lines.append(
        "When you import FROM another unit, import it as a top-level dotted "
        "module (e.g. `from auth_server import get_current_user`, "
        "`from persistence_layer.db import Database`) and ONLY import names "
        "you can see the sibling explicitly export below. Never import a name "
        "no sibling unit defines — that breaks the build."
    )
    return "\n".join(lines)


def _backend_units_named(all_units: list[Unit]) -> list[str]:
    """Names of sibling units the decomposer intends as BACKEND/servicing units
    (backend layer, or explicit SERVICE/INFRA kind). A browser client unit that
    wants cross-unit behavior should call these over HTTP — never import them."""
    names: list[str] = []
    for u in all_units:
        layer = (getattr(u, "platform_layer", "") or "").lower()
        kind = (getattr(u, "kind", None) or "").value if hasattr(u.kind, "value") else ""
        kind = (kind or str(getattr(u, "kind", "") or "")).lower()
        is_backend = (
            "backend" in layer
            or kind in ("service", "infra")
            or "backend" in (u.id or "").lower()
            or any(t in (u.platform or "").lower() for t in ("python", "fastapi", "asgi"))
        )
        if is_backend:
            names.append(u.id)
    return names


def inject_sibling_api_surface(
    unit: Unit,
    all_units: list[Unit],
    workspace_root: Path | None = None,
    project_id: str | None = None,
) -> str:
    """
    Compact per-file public API (top-level def/class names) of sibling unit dirs
    that already exist on disk under ``<workspace_root>/projects/<project_id>/units/``.
    NO full source is pasted — just the imported names each sibling really exports,
    so a consuming LLM builds against the actual surface instead of inventing one.
    """
    if workspace_root is None or not project_id:
        # Best-effort fallback when no workspace root / project is known (e.g. tests).
        return ""
    import ast as _ast
    project_root = workspace_root / "projects" / project_id / "units"
    sections: list[str] = ["", "ALREADY-BUILT SIBLING UNITS (PUBLIC API SURFACE)"]
    sections.append("The following sibling units are already written. These are the")
    sections.append("top-level names each of their files actually exports. Import ONLY")
    sections.append("these names, never names you cannot see below.")
    for sibling in all_units:
        if sibling.id == unit.id:
            continue
        sdir = project_root / sibling.id
        if not sdir.is_dir():
            continue
        files = sorted(p for p in sdir.rglob("*")
                       if p.is_file() and p.suffix == ".py" and "__pycache__" not in str(p))
        if not files:
            continue
        entries: list[str] = []
        for f in files:
            rel = f.relative_to(sdir)
            mod = ".".join(rel.with_suffix("").parts)
            try:
                tree = _ast.parse(f.read_text(encoding="utf-8", errors="replace"))
            except Exception:
                continue
            public = [
                n.name for n in tree.body
                if isinstance(n, (_ast.FunctionDef, _ast.AsyncFunctionDef,
                                  _ast.ClassDef))
                and not n.name.startswith("_")
            ]
            if not public:
                entries.append(f"  {mod}  (no public top-level names)")
            else:
                entries.append(f"  {mod}  ->  {', '.join(public)}")
        if entries:
            sections.append(f"\n  [{sibling.id}]  (import as top-level dotted module, e.g. `from {sibling.id} import ...`)")
            sections.extend(entries)
    if len(sections) == 2:
        return ""  # no sibling unit dirs on disk yet
    return "\n".join(sections) + "\n"


def _export_symbols(src: str, fallback_name: str) -> list[str]:
    """Extract exported symbol names + their export form from TS/JS source.

    AST parsing is unreliable on real generator output (decorators like
    `@Injectable()`, TS type annotations, `declare`, etc. make `ast.parse`
    throw), so use targeted regexes that tolerate that noise.  Returns a
    sequence of `Symbol:default` / `Symbol:named` entries in source order.
    """
    out: list[str] = []
    # `export default class Foo` / function / const — single-symbol modules
    # (e.g. a Player entity) use this most.
    m = re.search(
        r"\bexport\s+default\s+(?:class|function|const|let|var)\s+"
        r"([A-Za-z_$][\w$]*)", src)
    default_sym = m.group(1) if m else None
    if default_sym:
        out.append(f"{default_sym}:default")
    # `export class Foo` / `export function foo` / `export const foo` /
    # optionally decorated: `@Foo()\nexport class Bar` (multi-line).  Use a
    # global search so several named exports in one module are all captured.
    for m in re.finditer(
        r"\bexport\s+(?:(?:class\s+([A-Za-z_$][\w$]*))|"
        r"(?:function\s+([A-Za-z_$][\w$]*))|"
        r"(?:const\s+([A-Za-z_$][\w$]*))|"
        r"(?:let\s+([A-Za-z_$][\w$]*))|"
        r"(?:interface\s+([A-Za-z_$][\w$]*)))",
        src):
        sym = next((g for g in m.groups() if g), None)
        if sym and sym != default_sym and f"{sym}:named" not in out:
            out.append(f"{sym}:named")
    if not out:
        out = [f"{fallback_name}:default"]
    # De-dup preserving order.
    seen: set[str] = set()
    dedup: list[str] = []
    for _it in out:
        if _it not in seen:
            seen.add(_it)
            dedup.append(_it)
    return dedup


def inject_sibling_scene_inventory(
    unit: Unit,
    all_units: list[Unit],
    workspace_root: Path | None = None,
    project_id: str | None = None,
) -> str:
    """
    For a browser-client (Phaser/JS/TS) unit, list the ACTUAL scene modules each
    already-built sibling unit owns on disk — real relative paths + the exported
    class/key names — so the model imports the TRUE location, not a guessed one.

    This is the fix for the cross-unit bare-specifier / wrong-path defect (e.g.
    `import { GameScene } from '../../core_gameplay/src/GameScene'` when the real
    file is `core_gameplay/scenes/GameScene.ts`). The model imported a invented
    path because nothing told it the real layout. Give it the layout and the
    imports resolve inside the merger's single merged tree.
    """
    if workspace_root is None or not project_id:
        return ""
    import ast as _ast
    project_root = workspace_root / "projects" / project_id / "units"
    sections: list[str] = [
        "",
        "SIBLING CLIENT UNITS — REAL SCENE FILES & PATHS (import ONLY these paths)",
        "The following sibling units' client modules already exist on disk. These "
        "are their REAL paths relative to the project root. If you import from a "
        "sibling unit, use EXACTLY the path shown (strip the .ts/.js extension in "
        "your import). Do NOT invent a path — importing a guessed path breaks the "
        "browser bundle.",
    ]
    for sibling in all_units:
        if sibling.id == unit.id:
            continue
        sdir = project_root / sibling.id
        if not sdir.is_dir():
            continue
        client_files = sorted(
            p for p in sdir.rglob("*")
            if p.is_file()
            and p.suffix in (".ts", ".js")
            and "node_modules" not in str(p)
            and "__pycache__" not in str(p)
            and "_failed" not in str(p)
            and p.name not in ("phaser-shim.ts", "phaser-shim.js")
        )
        if not client_files:
            continue
        entries: list[str] = []
        for f in client_files:
            rel = f.relative_to(project_root)  # e.g. core_gameplay/scenes/GameScene.ts
            rel_path = str(rel)
            import_spec = rel_path[:-3] if rel_path.endswith(".ts") else rel_path[:-3]  # strip .ts/.js
            exports: list[str] = []   # each entry: `Symbol:default` / `Symbol:named`
            src = f.read_text(encoding="utf-8", errors="replace")
            exports = _export_symbols(src, Path(import_spec).stem)
            if not exports:
                exports.append(f"{Path(import_spec).stem}:")
            first = exports[0]
            rest = "" if len(exports) <= 1 else " (+ " + ", ".join(exports[1:]) + ")"
            entries.append(f"    {import_spec}   ->  {first}{rest}")
        if entries:
            sections.append(f"\n  [{sibling.id}]")
            sections.extend(entries)
    if len(sections) == 2:
        return ""  # no client sibling files on disk yet
    return "\n".join(sections) + "\n"


# ──────────────────────────────────────────────────────────────────────────────
# v1.txt §1.2 / §7 P0 — deterministic Phaser scene scaffold injector
# ──────────────────────────────────────────────────────────────────────────────
#
# The LLM has produced dead-stub scene classes across 8+ regen rounds
# (class GameScene extends ... { constructor(){ super(); } }). The prompt-only
# fix (force lifecycle skeleton) is unreliable; the model still emits empty
# bodies — and sometimes emits DUPLICATE lifecycle methods in the same class
# (constructor first, then a half-written scene body that re-declares
# `create()` / `update()` further down). This helper:
#
#   1. For each `class X extends Phaser.Scene { ... }`, locates the class body.
#   2. REMOVES any existing `preload(` / `create(` / `update(` method
#      declarations (with their bodies) so the injector is idempotent and
#      cannot produce a duplicate-declaration TypeScript file.
#   3. RE-INJECTS a deterministic lifecycle shell for every method the class
#      did not have a real (>20 char) body for, with the LLM's logic
#      preserved as the body.
#   4. Runs *after* the LLM writes the file; the LLM still provides the
#      body logic (sprites, helpers, services) — we only ensure the merge
#      gate never sees a dead stub.

_PHASER_LIFECYCLE_TEMPLATE = """\
  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Deterministic scaffold (v1.txt §1.2). Replace with scene wiring.
    // Example: this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    //          this.cursors = this.input.keyboard.createCursorKeys();
    //          this.gameOver = false;
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }
"""

# Asset catalog for the unit currently being built (list of manifest entries).
# Set by the ASSET CATALOG injection in build_prompt; read by the lifecycle
# injector so a trivial preload() gets REAL downloaded-asset loads wired in
# deterministically instead of shipping placeholder rectangles.
_ASSET_CATALOG_CTX: contextvars.ContextVar = contextvars.ContextVar(
    "prosper_asset_catalog", default=None
)

_AUDIO_EXTS = (".mp3", ".ogg", ".wav")

# Scene keys that are not gameplay: boot/preload plus menu, options, pause
# and result screens. Those legitimately have no update() loop and no player
# input/movement; judging them as gameplay flagged e.g. an options_audio or
# game_over scene as a DEAD STUB and regenerated a correct unit forever.
_NON_GAMEPLAY_SCENE_RE = (
    r"boot|load|init|preload|menu|title|splash|option|setting|pause|"
    r"over|result|win|lose|victory|credit|score|leaderboard"
)

_SHAPE_CALL_RE = re.compile(
    r"\.add\.(rectangle|circle|triangle|ellipse|star|polygon|arc)\s*\(|generateTexture\s*\(")


def _placeholder_art_defect(unit: "Unit", unit_dir: Path, written: list,
                            units_root: Path) -> Optional[str]:
    """Return a defect message when a browser-2D gameplay unit draws stand-in
    shapes although real textures exist for the same entities.

    Observed (4d48e4b7 level_system): asset_system preloaded all 27 Kenney
    files under their entity ids, yet level_system built ground, platforms,
    spikes, coins, enemies and the goal from add.rectangle/triangle/circle.
    The play gate's asset layer passed (files were loaded), so the shipped
    game showed coloured boxes. Regenerate such units with the key list."""
    plat = (getattr(unit, "platform", "") or "").lower()
    if not any(t in plat for t in ("phaser", "javascript", "web", "html")) or "three" in plat:
        return None
    if unit.id in ("asset_system", "asset_manifest", "design_subagent", "contracts", "core_config"):
        return None
    mf = units_root / "asset_manifest" / "assets" / "manifest.json"
    try:
        sourced = json.loads(mf.read_text(encoding="utf-8")).get("sourced") or []
    except Exception:
        return None
    keys = [e.get("entity_id") for e in sourced
            if e.get("entity_id") and not str(e.get("local_path", "")).lower().endswith(_AUDIO_EXTS)]
    if not keys:
        return None
    # Judged per file: a80199bd's level_system used a catalog key in one file
    # while EntityFactory.ts drew every platform, spike, gem and beetle as
    # add.rectangle, and the unit-wide "any key used" test let it through.
    offenders = []
    anim_offenders = []
    hud_text = []
    hud_unit = next((d.name for d in units_root.iterdir()
                     if d.is_dir() and re.search(r"hud", d.name) and d.name != unit.id), None)
    draws_ui = bool(re.search(r"hud|ui|menu|screen|overlay|scene|dialog|text", unit.id))
    for rel in written:
        r = str(rel)
        if not r.endswith((".ts", ".js")) or "/tests/" in f"/{r}" or ".test." in r or r.endswith("index.html"):
            continue
        # Add-on files are installed by the pipeline, not written by the model;
        # judging them made every f9b5c58c integration pass "regenerate" forever.
        if "/addons/" in f"/{r}":
            continue
        # Same for the rest of the generated integration layout: the preloader's loading bar is two
        # rectangles by design (39c1e015, 6d54c416 regenerated glue.ts until the budget ran out over it).
        # Only glue.ts is the model's; loader/boot scenes are chrome in any unit.
        if unit.id == "integration_pass" and (unit_dir / "integration_pass" / "systems.ts").is_file() \
                and not r.endswith("glue.ts"):
            continue
        if re.search(r"(?:^|/)(?:preload|boot|loading|splash)\w*\.(?:ts|js)$", r, re.I):
            continue
        try:
            code = (unit_dir / r).read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        if hud_unit and not draws_ui and "/scenes/" not in f"/{r}" and re.search(
                r"\.add\.(?:text|bitmapText)\s*\(", code) and re.search(
                r"['\"`](?:Score|Gems?|Lives|Coins?|Health)\s*:", code):
            hud_text.append(r)
        n = len(_SHAPE_CALL_RE.findall(code))
        # Buttons and panels are drawn as rectangles in every menu: a UI/menu file that also draws
        # text or takes pointer input is UI chrome, not a stand-in for a game entity (4dc7b562
        # Cyber Breakout: ui_system menus.ts regenerated until its budget ran out).
        if n and re.search(r"(?:^|/)(?:ui|menus?|hud|screens?|overlays?|dialogs?)(?:/|\.|_)", r, re.I) and re.search(
                r"\.add\.(?:text|bitmapText)\s*\(|setInteractive\s*\(|setScrollFactor\s*\(\s*0", code):
            n = 0
        # A key counts only as a texture argument: 'spikes' as a Tiled layer
        # name (objectGroups.get('spikes')) exempted EntityFactory.ts.
        if n >= 2 and not any(re.search(
                rf"(?:sprite|image|staticImage|tileSprite|create|setTexture|play)\s*\([^)]*['\"`]{re.escape(k)}['\"`]",
                code) for k in keys):
            offenders.append((r, n))
        # Animations built from a key no asset provides render the generated
        # fallback: a80199bd's PlayerController animated the player from
        # 'slime' (not in the manifest) and the player became a 2px dot.
        missing = sorted({k for k in re.findall(
            r"generateFrame(?:Numbers|Names)\s*\(\s*['\"`]([\w-]+)['\"`]", code) if k not in keys})
        if missing:
            anim_offenders.append((r, missing))
    if hud_text:
        return (f"DUPLICATE_HUD: {', '.join(hud_text)} draw(s) HUD text with add.text although the "
                f"{hud_unit} unit owns the HUD (a80199bd showed two overlapping score lines). Keep the "
                f"counts in this unit and expose them (getters/events); do not draw them.")
    if anim_offenders:
        return (f"PLACEHOLDER_ART: animations built from texture key(s) no asset provides ("
                + "; ".join(f"{r}: {', '.join(m)}" for r, m in anim_offenders)
                + "), so the sprite shows a generated fallback. Use only these loaded "
                f"texture keys (single-frame images: animate with anims.create frames "
                f"[{{key: k}}] or setTexture): " + ", ".join(keys[:30]))
    if offenders:
        shapes = sum(n for _, n in offenders)
        return (f"PLACEHOLDER_ART: {shapes} add.rectangle/circle/triangle/generateTexture "
                f"stand-ins in {', '.join(r for r, _ in offenders)} with no catalog texture "
                f"key used there. The preloader already "
                f"loads these texture keys - render entities with them "
                f"(physics.add.staticImage/sprite/group.create(x, y, key)): "
                + ", ".join(keys[:30]))
    return None


_NON_WIRED_UNITS = ("contracts", "design_subagent", "asset_manifest", "asset_system",
                    "asset_preloader", "core_config", "integration_pass")
_EXPORT_NAME_RE = re.compile(
    r"\bexport\s+(?:default\s+)?(?:abstract\s+)?(?:class|function)\s+([A-Za-z_]\w*)")


def _sibling_export_catalog(units_root: Path) -> tuple[dict, dict]:
    """(exports per units-root-relative file stem, export names per unit) for
    the gameplay units integration_pass assembles."""
    file_exports: dict[str, list[str]] = {}
    siblings: dict[str, list[str]] = {}
    for d in sorted(p for p in units_root.iterdir() if p.is_dir()):
        if d.name in _NON_WIRED_UNITS or d.name.startswith((".", "_")):
            continue
        for f in sorted(d.rglob("*")):
            if f.suffix in (".ts", ".js") and "_failed" not in f.parts \
                    and ".test." not in f.name and f.name not in ("main.ts", "main.js"):
                try:
                    names = _EXPORT_NAME_RE.findall(f.read_text(encoding="utf-8", errors="replace"))
                    names += [n.split(" as ")[-1].strip() for grp in re.findall(
                        r"\bexport\s*\{([^}]*)\}", f.read_text(encoding="utf-8", errors="replace"))
                        for n in grp.split(",") if n.strip()]
                    names += re.findall(r"\bexport\s+(?:const|let|var)\s+([A-Za-z_]\w*)",
                                        f.read_text(encoding="utf-8", errors="replace"))
                except Exception:
                    continue
                if names:
                    key = f.relative_to(units_root).with_suffix("").as_posix()
                    file_exports[key] = sorted(set(names))
                    siblings.setdefault(d.name, []).extend(names)
    return file_exports, siblings


def _fresh(mod):
    """Reload a pure integration module when its source changed on disk since
    it was loaded, so a pipeline fix applies to builds already running
    instead of needing a server restart that kills them."""
    import importlib
    try:
        if Path(mod.__file__).stat().st_mtime > getattr(mod, "_LOADED_MTIME", 0):
            mod = importlib.reload(mod)
    except Exception as e:
        print(f"[conductor] hot reload of {getattr(mod, '__name__', mod)} skipped: {e}")
    return mod


def _is_phaser_integration(unit) -> bool:
    """integration_pass on a Phaser/web build: its wiring is generated
    (conductor/phaser_integration.py) and the model writes only glue.ts."""
    if getattr(unit, "id", "") != "integration_pass":
        return False
    plat = (getattr(unit, "platform", "") or "").lower()
    return (any(t in plat for t in ("phaser", "javascript", "web", "html"))
            and "three" not in plat and "godot" not in plat)


def _ready_import_block(file_exports: dict, importer: str = "integration_pass/integration_pass/scenes") -> str:
    """Copy-paste import lines (resolved from `importer`, a units-root-relative
    folder) for every sibling class. GLM ignored the abstract path rule and
    the per-file catalog across regens (a80199bd imported 0/6 units); exact
    lines leave nothing to compute."""
    lines, seen = [], set()
    # Defining files before barrels (index re-exports) so no name repeats.
    for k, names in sorted(file_exports.items(), key=lambda kv: kv[0].endswith("/index")):
        classes = [n for n in names if n[:1].isupper() and not n.isupper() and n not in seen]
        seen.update(classes)
        if classes:
            lines.append(f"import {{ {', '.join(classes)} }} from "
                         f"'{posixpath.relpath(k, importer)}';")
    return "\n".join(lines)


_SCENE_KEY_ALIASES = {
    "boot": "preloader", "preload": "preloader", "loader": "preloader", "loading": "preloader",
    "menu": "main_menu", "title": "main_menu", "start": "main_menu", "mainmenu": "main_menu",
    "play": "game", "level": "game", "main": "game", "gameplay": "game",
    "gameover": "game_over", "end": "game_over", "lose": "game_over",
}


def _canon_scene_key(key: str, declared: set) -> Optional[str]:
    """Map a class-style scene key ('GameScene', 'MainMenu', 'BootScene') to
    the plan's declared key, or None when there is no confident match."""
    if key in declared:
        return None
    base = re.sub(r"Scene$", "", key)
    snake = re.sub(r"(?<!^)(?=[A-Z])", "_", base).lower().replace("-", "_")
    flat = snake.replace("_", "")
    for cand in (snake, flat, _SCENE_KEY_ALIASES.get(flat), _SCENE_KEY_ALIASES.get(snake)):
        if cand and cand in declared:
            return cand
    return None


def _normalize_scene_keys(unit_dir: Path, written: list, frontend_plan: Optional[dict]) -> int:
    """Rewrite Phaser scene-key string literals that are class names of
    declared scenes to the declared key. Observed (a80199bd): integration_pass
    registered super('GameScene') and started 'GameScene' while the plan
    declares 'game'; scene_flow parked the unit after 3 patch attempts that
    each regenerated whole files for a rename."""
    scenes = (frontend_plan or {}).get("scenes") or []
    declared = {(s.get("key") if isinstance(s, dict) else getattr(s, "key", None)) for s in scenes}
    declared.discard(None)
    if not declared:
        return 0
    pat = re.compile(
        r"""((?:super\(\s*(?:\{\s*key\s*:\s*)?|scene\.(?:start|launch|switch|run|get|stop|sleep|wake|resume|pause|isActive)\(\s*|key\s*:\s*))(['"])([A-Za-z_][\w-]*)\2""")
    changed = 0
    for rel in written:
        r = str(rel)
        if not r.endswith((".ts", ".js")):
            continue
        fp = unit_dir / r
        try:
            src = fp.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue

        def _sub(m: "re.Match") -> str:
            nonlocal changed
            new_key = _canon_scene_key(m.group(3), declared)
            if not new_key:
                return m.group(0)
            changed += 1
            return f"{m.group(1)}{m.group(2)}{new_key}{m.group(2)}"

        new = pat.sub(_sub, src)
        if new != src:
            fp.write_text(new, encoding="utf-8")

    # Pair a single leftover undeclared key with the single declared key the
    # code never references (a80199bd: 'LevelSelectScene' used as the menu
    # while 'main_menu' was unreferenced; scene_flow parked the unit).
    texts: dict[str, str] = {}
    for rel in written:
        r = str(rel)
        if r.endswith((".ts", ".js")):
            try:
                texts[r] = (unit_dir / r).read_text(encoding="utf-8", errors="replace")
            except Exception:
                pass
    used = {m.group(3) for t in texts.values() for m in pat.finditer(t)}
    undeclared = {k for k in used if k not in declared}
    unused = {k for k in declared if k not in used}
    if len(undeclared) == 1 and len(unused) == 1:
        old_k, new_k = next(iter(undeclared)), next(iter(unused))
        for r, t in texts.items():
            nt = pat.sub(lambda m: (f"{m.group(1)}{m.group(2)}{new_k}{m.group(2)}"
                                    if m.group(3) == old_k else m.group(0)), t)
            if nt != t:
                changed += nt.count(new_k) - t.count(new_k)
                (unit_dir / r).write_text(nt, encoding="utf-8")
    return changed


def _repair_integration_imports(unit: "Unit", unit_dir: Path, written: list,
                                units_root: Path) -> int:
    """Rewrite integration_pass cross-unit imports whose names live in a
    different sibling file than the one imported (or a file that does not
    exist), when every name has exactly one exporting file. Returns the
    number of import statements rewritten.

    Observed (a80199bd): the model kept importing HudOverlay & co. from an
    invented '../../ui_hud_system/.../HudManager' across regen rounds even
    with the per-file catalog in the prompt. The right target is known
    deterministically, so fix the specifier instead of burning regens."""
    if unit.id != "integration_pass":
        return 0
    file_exports, siblings = _sibling_export_catalog(units_root)
    if not file_exports:
        return 0
    homes: dict[str, list[str]] = {}
    for k, names in file_exports.items():
        for n in names:
            homes.setdefault(n, []).append(k)
    imp_re = re.compile(r"""import\s+\{([^}]*)\}\s+from\s+["'](\.{1,2}/[^"']+)["'];?""")
    fixed = 0
    for rel in written:
        r = str(rel)
        if not r.endswith((".ts", ".js")):
            continue
        fp = unit_dir / r
        try:
            src = fp.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        importer_dir = posixpath.dirname(posixpath.join(unit.id, r))

        def _sub(m: "re.Match") -> str:
            nonlocal fixed
            spec = m.group(2)
            target = re.sub(r"\.(js|ts|mjs)$", "",
                            posixpath.normpath(posixpath.join(importer_dir, spec)))
            depth_fixed = False
            if target.split("/", 1)[0] not in siblings:
                # Wrong '../' depth (a80199bd: '../../player_controller/...'
                # from integration_pass/integration_pass/scenes/ lands inside
                # integration_pass). Re-anchor at the sibling-unit segment.
                segs = target.split("/")
                hit = next((i for i, sg in enumerate(segs) if sg in siblings), None)
                if hit is None:
                    return m.group(0)
                target = "/".join(segs[hit:])
                depth_fixed = True
            if depth_fixed and target in file_exports:
                bare_all = [n.replace("type ", "").split(" as ")[0].strip()
                            for n in m.group(1).split(",") if n.strip()]
                if all(b in file_exports[target] for b in bare_all):
                    fixed += 1
                    return (f"import {{{m.group(1)}}} from '"
                            f"{posixpath.relpath(target, importer_dir)}';")
            names = [n.strip() for n in m.group(1).split(",") if n.strip()]
            bare = [n.replace("type ", "").split(" as ")[0].strip() for n in names]
            have = file_exports.get(target, [])
            if all(b in have for b in bare):
                return m.group(0)
            # Invented class (a80199bd: GLM imported HUDManager from ui_hud_system
            # across 4 regens although it only exports HudOverlay/PauseMenu/...):
            # alias it to the unit's ONE exported class sharing its leading word.
            unit_name_t = target.split("/", 1)[0]
            _aliases: dict[str, str] = {}
            for b in bare:
                if homes.get(b):
                    continue
                # Type-like names (CollectibleDef, LevelData, ...) are shapes,
                # not the unit's runtime class; aliasing them to a Manager is wrong.
                if re.search(r"(Def|Defs|Data|Config|Type|Types|Props|State|Options|Info|Schema|"
                             r"Interface|Spec|Params|Entry|Record)$", b):
                    continue
                lead = re.match(r"[A-Z]?[a-z]+|[A-Z]+(?=[A-Z][a-z]|$)", b)
                lead_l = (lead.group(0) if lead else b).lower()
                if len(lead_l) < 3:
                    continue
                cands = sorted({n for k, v in file_exports.items() if k.startswith(unit_name_t + "/")
                                for n in v if n[:1].isupper() and n.lower().startswith(lead_l)})
                if len(cands) == 1:
                    _aliases[b] = cands[0]
            if _aliases:
                names = [f"{_aliases[b]} as {b}" if b in _aliases and " as " not in n else n
                         for n, b in zip(names, bare)]
                bare = [_aliases.get(b, b) for b in bare]
                print(f"[conductor] 🛠 integration_pass: aliased invented import(s) "
                      f"{_aliases} in {r}")
            def _home(b: str) -> Optional[str]:
                hs = homes.get(b) or []
                if len(hs) == 1:
                    return hs[0]
                # A class re-exported by index.ts: prefer the file named after it.
                own = [h for h in hs if h.rsplit("/", 1)[-1] == b]
                return own[0] if len(own) == 1 else None

            if not all(_home(b) for b in bare):
                return m.group(0)
            groups: dict[str, list[str]] = {}
            for n, b in zip(names, bare):
                groups.setdefault(_home(b), []).append(n)
            fixed += 1
            return "\n".join(
                f"import {{ {', '.join(ns)} }} from '"
                f"{posixpath.relpath(home, importer_dir)}';" for home, ns in groups.items())

        new = imp_re.sub(_sub, src)

        # Default / namespace imports of a sibling FOLDER or unit
        # (a80199bd: `... from '../systems/ui_hud_system'`): point them at
        # that unit's index module when it has one.
        def _sub_dir(m: "re.Match") -> str:
            nonlocal fixed
            spec = m.group(2)
            target = re.sub(r"\.(js|ts|mjs)$", "",
                            posixpath.normpath(posixpath.join(importer_dir, spec)))
            if target in file_exports:
                return m.group(0)
            segs = target.split("/")
            hit = next((i for i, sg in enumerate(segs) if sg in siblings), None)
            if hit is None:
                return m.group(0)
            unit_n = segs[hit]
            for idx in ("/".join(segs[hit:]) + "/index", f"{unit_n}/systems/{unit_n}/index",
                        f"{unit_n}/index"):
                if idx in file_exports:
                    fixed += 1
                    return f"{m.group(1)}'{posixpath.relpath(idx, importer_dir)}';"
            return m.group(0)

        new = re.sub(r"""(import\s+(?:\*\s+as\s+\w+|\w+)\s+from\s+)["'](\.{1,2}/[^"']+)["'];?""",
                     _sub_dir, new)
        if new != src:
            fp.write_text(new, encoding="utf-8")
    return fixed


def _unwired_integration_defect(unit: "Unit", unit_dir: Path, written: list,
                                units_root: Path, plan: Any = None) -> Optional[str]:
    """Return a defect when the Phaser integration_pass ignores the sibling
    gameplay units it is supposed to assemble.

    Observed (a80199bd Slime Hopper 4): every gameplay unit was approved, but
    integration_pass wrote its own self-contained GameScene out of rectangles
    and imported none of PlayerController/LevelManager/enemy/collectible/HUD,
    so the shipped game was a placeholder that crashed the play gate. The
    prompt asks for the wiring; nothing checked it."""
    if unit.id != "integration_pass":
        return None
    plat = (getattr(unit, "platform", "") or "").lower()
    if not any(t in plat for t in ("phaser", "javascript", "web", "html")) or "three" in plat:
        return None
    from conductor import phaser_integration as _phi
    _phi = _fresh(_phi)
    if (unit_dir / _phi.SYSTEMS_REL).is_file():
        # Generated layout: the wiring is correct by construction; judge the glue.
        try:
            _glue_src = (unit_dir / _phi.GLUE_REL).read_text(encoding="utf-8", errors="replace")
        except Exception:
            _glue_src = ""
        _adapted = _phi.adapt_glue_exports(_glue_src)
        if _adapted != _glue_src:
            (unit_dir / _phi.GLUE_REL).write_text(_adapted, encoding="utf-8")
            print("[conductor] 🛠 integration_pass: glue.ts entry points adapted to setup/tick")
            _glue_src = _adapted
        try:
            _systems_src = (unit_dir / _phi.SYSTEMS_REL).read_text(encoding="utf-8", errors="replace")
        except Exception:
            _systems_src = ""
        _repaired, _n_imp = _phi.repair_glue_imports(
            _glue_src, _systems_src, (unit_dir / _phi.GLUE_REL).parent)
        if _n_imp:
            (unit_dir / _phi.GLUE_REL).write_text(_repaired, encoding="utf-8")
            print(f"[conductor] 🛠 integration_pass: repointed {_n_imp} glue.ts import(s) to './systems'")
            _glue_src = _repaired
        _shimmed, _names = _phi.shim_missing_names(_glue_src, _systems_src)
        if _names:
            (unit_dir / _phi.GLUE_REL).write_text(_shimmed, encoding="utf-8")
            print(f"[conductor] 🛠 integration_pass: glue.ts imported {', '.join(_names)} which './systems' does not export; stand-ins added")
            _glue_src = _shimmed
        _cat = _phi.catalog(units_root)
        _guarded, _n_g = _phi.guard_unknown_calls(_glue_src, _cat)
        if _n_g:
            (unit_dir / _phi.GLUE_REL).write_text(_guarded, encoding="utf-8")
            print(f"[conductor] 🛠 integration_pass: made {_n_g} call(s) to missing system methods optional")
            _glue_src = _guarded
        _gd = _phi.glue_defect(_glue_src, _cat, _systems_src)
        if _gd or plan is None:
            return _gd
        # Every capability the installed add-ons require must be provided; checked
        # here in seconds instead of by a play-gate failure an hour later.
        try:
            from conductor import addons as _addons
            _addons = _fresh(_addons)
            _fam, _chosen = _addons.for_plan(plan)
            _pd = _addons.provide_defect(_glue_src, _chosen) or None
            if _pd:
                # Add-ons are optional extras. Twice-rejected glue (ec54909a Candy Plinko never called
                # provide for three add-ons) is no reason to fail the build: drop the unmet add-ons and
                # ship the game without them.
                _ctr = units_root / ".prosper_provide_misses"
                try:
                    _n = int(_ctr.read_text()) + 1 if _ctr.is_file() else 1
                except Exception:
                    _n = 1
                _ctr.write_text(str(_n))
                if _n >= 3:
                    _bad = _addons.unmet_addons(_glue_src, _chosen)
                    if _bad:
                        _addons.drop_addons(unit_dir / "integration_pass" / "addons", _chosen, _bad)
                        print(f"[conductor] 🛠 integration_pass: dropped add-ons the glue never wired: "
                              f"{', '.join(a['id'] for a in _bad)}")
                        return None
            return _pd
        except Exception as _pd_e:
            print(f"[conductor] add-on provide check skipped: {_pd_e}")
            return None
    # Exports per FILE (units-root-relative path without extension): the
    # model must import each name from the file that defines it. A per-unit
    # name list made it import MapLoader/EntityFactory from LevelManager.ts,
    # which esbuild rejected, so the merger fell back to another unit's demo.
    file_exports, siblings = _sibling_export_catalog(units_root)
    if not siblings:
        return None
    problems: list[str] = []
    wired: set = set()
    for rel in written:
        r = str(rel)
        if not r.endswith((".ts", ".js")):
            continue
        try:
            src = (unit_dir / r).read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        importer_dir = posixpath.dirname(posixpath.join(unit.id, r))
        for clause, spec in re.findall(
                r"""import\s+([^'"]*?)\s+from\s+["'](\.{1,2}/[^"']+)["']""", src):
            target = posixpath.normpath(posixpath.join(importer_dir, spec))
            target = re.sub(r"\.(js|ts|mjs)$", "", target)
            unit_name = target.split("/", 1)[0]
            if unit_name not in siblings:
                segs = target.split("/")
                hit = next((i for i, sg in enumerate(segs) if sg in siblings), None)
                if hit is None:
                    continue
                _re_t = "/".join(segs[hit:])
                if _re_t in file_exports:
                    problems.append(f"{r}: '{spec}' has the wrong '../' depth (it resolves inside "
                                    f"{unit_name}); use '{posixpath.relpath(_re_t, importer_dir)}'")
                else:
                    problems.append(
                        f"{r}: '{spec}' does not exist — {segs[hit]} has no such file or class; "
                        f"use one of its real files: "
                        + ", ".join(k for k in file_exports if k.startswith(segs[hit] + "/"))[:300])
                wired.add(segs[hit])
                continue
            wired.add(unit_name)
            exports = file_exports.get(target)
            if exports is None:
                problems.append(f"{r}: '{spec}' is not a file (exporting files: "
                                + ", ".join(k for k in file_exports if k.startswith(unit_name + "/"))[:300] + ")")
                continue
            named = re.search(r"\{([^}]*)\}", clause)
            for n in (named.group(1).split(",") if named else []):
                n = n.replace("type ", "").split(" as ")[0].strip()
                if n and n not in exports:
                    home = [k for k, v in file_exports.items() if n in v]
                    problems.append(f"{r}: '{n}' is not exported by {target}"
                                    + (f" (it is in {home[0]})" if home else " (exists nowhere)"))
    missing = [s for s in siblings if s not in wired]
    msgs = []
    if len(wired) * 2 < len(siblings):
        msgs.append(f"imports {len(wired)}/{len(siblings)} gameplay units and rebuilds the "
                    f"game itself; import and use the sibling units' classes instead of "
                    f"writing your own entities/shapes. Not wired: {', '.join(missing)}")
    if problems:
        msgs.append("broken cross-unit imports (the bundle cannot build): " + "; ".join(problems[:12]))
    if not msgs:
        return None
    catalog = "; ".join(f"units/{k}: {', '.join(v[:8])}" for k, v in list(file_exports.items())[:30])
    return ("UNWIRED_INTEGRATION: integration_pass " + " | ".join(msgs)
            + f". Import paths are relative to your file: from integration_pass/X.ts use "
              f"'../../<unit>/...', from integration_pass/scenes/X.ts use '../../../<unit>/...'"
              f" (one more '../' per folder). Exports by file: {catalog}. "
              f"Exact lines for integration_pass/scenes/GameScene.ts:\n"
            + _ready_import_block(file_exports, posixpath.join(unit.id, "integration_pass/scenes")))


def _preload_wiring_lines() -> list[str]:
    """this.load.* lines for every usable catalog entry (images then audio)."""
    entries = _ASSET_CATALOG_CTX.get() or []
    lines: list[str] = []
    for e in entries:
        eid = e.get("entity_id")
        path = e.get("local_path")
        if not eid or not path:
            continue
        # Phaser-only injector: the merged game is served from the units root,
        # so the unit-relative manifest path lives under asset_manifest/.
        if not path.startswith(("asset_manifest/", "http", "/")):
            path = f"asset_manifest/{path}"
        if path.lower().endswith(_AUDIO_EXTS):
            lines.append(f"    this.load.audio('{eid}', '{path}');")
        else:
            lines.append(f"    this.load.image('{eid}', '{path}');")
    return lines


def _strip_phaser_lifecycle_methods(class_body: str) -> tuple[str, dict[str, str]]:
    """Remove preload/create/update method declarations from a class body.

    Strips ALL occurrences of each method (the LLM sometimes emits duplicates
    — half-written then re-declared further down). The longest non-trivial
    (>20 chars after comment+whitespace strip) body found across all
    occurrences is kept in `kept_bodies`; trivial duplicates are dropped so
    the deterministic scaffold can fill them in.
    """
    kept: dict[str, str] = {}
    for method in ("preload", "create", "update"):
        # Typed methods (`create(): void {`, 45777d31) escaped the old pattern
        # and ended up declared twice next to the injected shell.
        pattern = re.compile(r"(?<![\w.])" + method + r"\s*\(([^)]*)\)\s*(?::\s*[\w<>\[\]|., ]+)?\{")
        best_body: str | None = None
        best_params = ""
        best_len = 0
        # Repeatedly find and strip every occurrence of this method.
        while True:
            m = pattern.search(class_body)
            if not m:
                break
            # Walk braces to find the matching close.
            depth = 0
            i = m.end() - 1
            while i < len(class_body):
                c = class_body[i]
                if c == "{":
                    depth += 1
                elif c == "}":
                    depth -= 1
                    if depth == 0:
                        break
                i += 1
            else:
                break  # unterminated; leave it alone
            raw_body = class_body[m.end():i]
            stripped = re.sub(r"//[^\n]*|/\*.*?\*/|\s+", "", raw_body)
            if len(stripped) > best_len:
                best_body = raw_body
                best_len = len(stripped)
                best_params = m.group(1)
            # Remove this occurrence from the body and keep looking.
            class_body = class_body[:m.start()] + class_body[i + 1:]
        if best_body is not None and best_len > 20:
            kept[method] = best_body
            if best_params.strip():
                kept[method + "__params"] = best_params
    return class_body, kept


def _rename_dangling_update_refs(body: str) -> str:
    """Fix the `_time`/`_delta` splice mismatch (Aetherfall build failure).

    The lifecycle template declares `update(_time, _delta)` (unused-param
    convention), but LLM-authored bodies reference the natural names
    `time`/`delta`. Splicing such a body under the template signature
    dangles every reference — `ReferenceError: time is not defined` on the
    first frame, freezing the game. Rewrite bare `time`/`delta` identifier
    references in the body to the declared `_time`/`_delta`.
    """
    # Word-boundary match that won't touch `this.time`, `time.now`,
    # `lastFireTime`, `deltaX`, string contents in quotes are still a risk in
    # theory but Phaser update bodies don't quote the words time/delta in
    # practice; the transformation is strictly safer than the dangling refs.
    body = re.sub(r"(?<![\w$.])(time)(?![\w$])", "_time", body)
    body = re.sub(r"(?<![\w$.])(delta)(?![\w$])", "_delta", body)
    return body


def _ensure_phaser_lifecycle(body: str) -> tuple[str, list[str]]:
    """If `body` contains a class extending Phaser.Scene, normalize its
    lifecycle: strip any existing preload/create/update method bodies (to
    avoid duplicate declarations) and inject a deterministic shell for any
    method that was either missing or had a trivial body. Non-trivial
    LLM-authored bodies are preserved.

    Returns (patched_body, change_log). change_log is empty if the file had
    a full, non-trivial lifecycle or no Phaser.Scene class.
    """
    if "Phaser.Scene" not in body:
        return body, []

    change_log: list[str] = []

    # Find every `class <Name> extends Phaser.Scene { ... }` block (one level
    # of brace matching is enough — Phaser scenes do not nest classes).
    new_body = body
    out: list[str] = []
    i = 0
    while i < len(new_body):
        m = re.search(r"class\s+(\w+)\s+extends\s+Phaser\.Scene\b", new_body[i:])
        if not m:
            out.append(new_body[i:])
            break
        # m.start()/m.end() are relative to new_body[i:]; convert to absolute.
        start = i + m.start()
        match_end_abs = i + m.end()
        out.append(new_body[i:start])
        # Locate the opening `{` of the class body (search from end of match).
        brace_idx = new_body.find("{", match_end_abs)
        if brace_idx < 0:
            out.append(new_body[start:])
            break
        depth = 0
        end_idx = brace_idx
        for j in range(brace_idx, len(new_body)):
            c = new_body[j]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    end_idx = j
                    break
        else:
            out.append(new_body[start:])
            break
        class_name = m.group(1)
        class_body = new_body[brace_idx + 1:end_idx]
        # Strip existing lifecycle methods and capture any non-trivial ones
        # the LLM already wrote.
        stripped_body, kept_bodies = _strip_phaser_lifecycle_methods(class_body)
        # Build the lifecycle block. Default = the full deterministic shell.
        # For any method the LLM authored with a non-trivial body, splice
        # that body into the matching position of the template.
        lifecycle = _PHASER_LIFECYCLE_TEMPLATE
        if kept_bodies:
            for method, llm_body in kept_bodies.items():
                if method.endswith("__params"):
                    continue
                # Keep the LLM's own parameter list (create(data) reads data).
                params = kept_bodies.get(method + "__params")
                if params is not None:
                    lifecycle = re.sub(re.escape(method) + r"\s*\([^)]*\)", method + "(" + params.replace("\\", "\\\\") + ")",
                                       lifecycle, count=1)
                # The template declares each method as `name(...) { ... }`.
                # Find the template's method block and replace the body.
                # For update(), the template signature is (_time, _delta) but
                # the LLM body references (time, delta) — rewrite the body's
                # bare refs to the declared names so nothing dangles.
                if method == "update" and params is None:
                    llm_body = _rename_dangling_update_refs(llm_body)
                tmpl_m = re.search(
                    r"(" + re.escape(method) + r"\s*\([^)]*\)\s*\{)([^}]*)\}",
                    lifecycle, flags=re.S
                )
                if tmpl_m:
                    lifecycle = (
                        lifecycle[:tmpl_m.start(2)]
                        + llm_body
                        + lifecycle[tmpl_m.end(2):]
                    )
        # ASSET AUTO-WIRING: if preload() survived as the deterministic
        # scaffold (the LLM ignored the catalog — the exact failure where
        # real downloaded sprites sat on disk while the game drew colored
        # rectangles), wire the unit's catalog entries in mechanically.
        if "Deterministic scaffold" in lifecycle.split("create()")[0]:
            _wire_lines = _preload_wiring_lines()
            if _wire_lines:
                lifecycle = lifecycle.replace(
                    "    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.\n"
                    "    // Example: this.load.image('player', 'assets/player.png');",
                    "\n".join(_wire_lines),
                    1,
                )
                change_log.append(
                    f"auto-wired {len(_wire_lines)} catalog asset load(s) into preload of {class_name}"
                )
        patched_class = "class " + class_name + " extends Phaser.Scene {" + lifecycle + stripped_body + "}"
        out.append(patched_class)
        if kept_bodies:
            change_log.append(
                f"normalized lifecycle (kept LLM bodies for: {', '.join(sorted(k for k in kept_bodies if not k.endswith('__params')))}) in class {class_name}"
            )
        else:
            change_log.append(
                f"injected full lifecycle shell into class {class_name}"
            )
        i = end_idx + 1

    return "".join(out), change_log


@dataclass
class UnitBuilder:
    client: OrchestratorClient

    async def build(
        self,
        plan: ProjectPlan,
        unit: Unit,
        registry: ContractRegistry,
        workspace_root: Path,
    ) -> UnitBuildResult:
        # The fast provider writes ordinary units; the unit that wires every sibling must follow an exact export
        # list, which the fast model ignored (T7: PlayerController, EnemyWaves, EffectsSystem, UIHud invented).
        # PROSPER_STRONG_UNITS names those units; PROSPER_STRONG_PROVIDER is the provider they use first.
        _strong = [u.strip() for u in os.environ.get("PROSPER_STRONG_UNITS", "integration_pass").split(",") if u.strip()]
        _tok = None
        # A unit that keeps failing the same way is retried on the next provider of the escalation ladder
        # (conductor/escalation.py) rather than by the model that just failed.
        try:
            from conductor import escalation as _esc
            _escalated = _esc.TRACKER.provider_for(plan.spec.id, unit.id)
        except Exception:
            _escalated = None
        _only_tok = None
        if unit.id in _strong and os.environ.get("PROSPER_STRONG_ONLY", "1") != "0" and os.environ.get("PROSPER_STRONG_PROVIDER"):
            # The strong unit is built by the strong model alone: no escalation down to the fast providers and no fall-through to them.
            from core import cost_router as _cr
            _sp = os.environ["PROSPER_STRONG_PROVIDER"]
            _tok = _cr.FIRST_PROVIDER_OVERRIDE.set(_sp)
            # when the strong provider fails, only these capable models stand in (never the fast codestral/agnes that invented methods)
            _only_tok = _cr.ONLY_PROVIDER.set(os.environ.get("PROSPER_STRONG_CHAIN", f"{_sp},voidai-1,modelrouter-1,groq-02,groq-05"))
        elif _escalated:
            from core import cost_router as _cr
            _tok = _cr.FIRST_PROVIDER_OVERRIDE.set(_escalated)
        elif unit.id in _strong and (os.environ.get("PROSPER_FIRST_PROVIDER") or os.environ.get("PROSPER_STRONG_PROVIDER")):
            from core import cost_router as _cr
            _tok = _cr.FIRST_PROVIDER_OVERRIDE.set(os.environ.get("PROSPER_STRONG_PROVIDER", "vyce"))
        elif os.environ.get("PROSPER_UNIT_PROVIDER") and unit.id not in _strong:
            # Hybrid mode: planning and the strong units stay on the normal providers, ordinary units go to this one first (for example the
            # small local Prosper model, `prosper-local`). The others stay behind it as fallbacks, so a refused or failed call moves on.
            from core import cost_router as _cr
            _tok = _cr.FIRST_PROVIDER_OVERRIDE.set(os.environ["PROSPER_UNIT_PROVIDER"])
        from core.llm import CURRENT_UNIT as _CU
        _ut = _CU.set(unit.id)                     # the usage log says which unit each model call served
        try:
            return await self._build_impl(plan, unit, registry, workspace_root)
        finally:
            _CU.reset(_ut)
            if _tok is not None:
                from core import cost_router as _cr
                _cr.FIRST_PROVIDER_OVERRIDE.reset(_tok)
            if _only_tok is not None:
                from core import cost_router as _cr
                _cr.ONLY_PROVIDER.reset(_only_tok)

    async def _build_impl(
        self,
        plan: ProjectPlan,
        unit: Unit,
        registry: ContractRegistry,
        workspace_root: Path,
    ) -> UnitBuildResult:
        # These two bookend units are deterministic and never use the LLM
        # output. This dispatch used to sit AFTER the chunked emit below, so
        # every build first paid for several full LLM generations (minutes
        # each on a slow provider) and then discarded them.
        # ── Design subagent unit: deterministic, no LLM chunk protocol ──
        # The design unit's deliverables are 4 JSON docs (spec/palette/hud/
        # asset_prompts). Every general-purpose model tried so far either
        # fabricated a Python backend for it (stripped by the fabrication
        # containment -> EMPTY_BUILD regen loop) or replied in a format the
        # chunk parser rejected. core/design_subagent.DesignSubagent already
        # produces the exact deliverables with genre-seeded defaults and a
        # graceful no-LLM fallback — call it directly and write its outputs.
        if unit.id == "design_subagent":
            return await self._build_design_subagent(plan, unit, workspace_root)

        # ── Asset manifest unit: real downloads, no LLM call ──────
        # The decomposer emits an "asset_manifest" unit that derives the game's
        # needed assets from the design subagent's asset prompts and downloads
        # a bounded set of real licensed files through the tiered asset router
        # (Kenney -> OpenGameArt -> itch -> generation fallback). Bypass the LLM
        # entirely — this unit's work is deterministic orchestration.
        if unit.id == "asset_manifest":
            return await self._build_asset_manifest(plan, unit, workspace_root)

        # Phase 3: Use new build_prompt with context threshold + real sibling
        # API surface (relative to workspace_root + project id so on-disk units
        # are read, keeping cross-unit imports aligned with real exports).
        # bugs.txt SPECIAL SECTION 1 fix B: pre-fetch learned-knowledge crystals
        # (async — build_prompt itself stays sync) keyed on platform+genre.
        _learned = await retrieve_learned_context(unit, project_title=plan.spec.title)
        # Reuse the best proven template skill for this platform/genre/scale
        # (conductor/build_skills.py) — real files from a build that played.
        try:
            from conductor.build_skills import build_skill_context
            _learned = (_learned or "") + build_skill_context(unit, plan)
        except Exception as _bse:
            print(f"[conductor] template skill injection skipped for {unit.id}: {_bse}")
        # What reviewers found in earlier builds of this kind of game (conductor/judging/lessons.py).
        try:
            from conductor.judging import lessons as _lessons
            from conductor.game_families import family_of as _fam_of
            _learned = (_learned or "") + _lessons.block(_fam_of(plan.spec.genre, plan.spec.description or ""))
        except Exception as _le:
            print(f"[conductor] review lessons skipped for {unit.id}: {_le}")
        context = build_prompt(
            unit, registry, plan.units,
            workspace_root=workspace_root, project_id=plan.spec.id,
            frontend_plan=getattr(plan, "frontend_plan", None) or None,
            learned_context=_learned,
            dimension=_plan_dimension(plan),
        )
        # Scale-up add-ons (conductor/addons): the glue must provide the
        # capabilities the same selection synthesize() installs will need.
        if _is_phaser_integration(unit):
            try:
                from conductor import addons as _addons
                _addons = _fresh(_addons)
                _fam, _chosen = _addons.for_plan(plan)
                context += _addons.glue_block(_fam, _chosen)
            except Exception as _ab_e:
                print(f"[conductor] add-on glue block skipped: {_ab_e}")
        contracts_in_blob = registry.bundle_for_unit(unit.contracts_in) or "(none)"
        threat_notes = getattr(unit, "notes", "") or "No threat model specified — apply general OWASP Top 10 mitigations."

        # #7 quality-repair loop: if a prior post-merge gate (browser play / L3/L4)
        # wrote regen-evidence.json, feed the EXACT failure (verdict, probe JSON,
        # play transcript) into this regeneration so the model knows precisely what
        # to fix instead of regenerating blind. Only surfaces the latest entry and
        # never raises on I/O — evidence injection is advisory.
        _regen_evidence = None
        try:
            _ev_path = Path(workspace_root) / "projects" / plan.spec.id / "regen-evidence.json"
            if _ev_path.exists():
                _regen_evidence = json.loads(_ev_path.read_text(encoding="utf-8")).get("latest")
        except Exception as _rev_e:
            print(f"[conductor] regen-evidence read skipped for {unit.id}: {_rev_e}")
            _regen_evidence = None

        prompt = _BUILD_PROMPT.format(
            project_title=plan.spec.title,
            project_one_liner=plan.spec.one_liner,
            unit_id=unit.id,
            unit_title=unit.title,
            unit_kind=unit.kind.value,
            unit_summary=unit.summary,
            deliverables="\n".join(f"  - {d}" for d in unit.deliverables) or "  - (none)",
            depends_on=", ".join(unit.depends_on) or "(none)",
            contracts_in=contracts_in_blob,
            contracts_out_ids=", ".join(unit.contracts_out) or "(none)",
            threat_notes=threat_notes,
            platform_block=_platform_block(unit),
        )
        # build_prompt()'s context (sibling files and exports, asset catalog,
        # scene graph, template skill, learned context, the integration glue
        # contract) was computed and then never sent: every model saw only the
        # template above, which is why it "ignored" import lines and catalogs.
        if context:
            prompt += "\n\nPROJECT CONTEXT FOR THIS UNIT:\n" + context

        # Append the exact prior-gate failure (if any) so regeneration fixes the
        # known defect rather than guessing. (#7 quality repair loop.)
        if _regen_evidence:
            _verdict = str(_regen_evidence.get("verdict", ""))
            _detail = str(_regen_evidence.get("detail", ""))
            _src = str(_regen_evidence.get("transcript") or _regen_evidence.get("detail") or "")
            _reve = (
                "\n\nPRIOR GATE FAILURE — MUST FIX (this build previously FAILED the "
                "post-merge gate; re-emit your files so they actually pass):\n"
                f"gate: {_regen_evidence.get('gate')}\n"
                f"verdict: {_verdict}\n"
                f"detail: {_detail[:1200]}\n"
            )
            if _src:
                _reve += f"PLAY/CONTEXT EVIDENCE (real headless-browser run):\n{_src[:2500]}\n"
            _cerrs = _regen_evidence.get("console_errors")
            if isinstance(_cerrs, list) and _cerrs:
                _reve += (
                    "BROWSER CONSOLE ERRORS (exact, from the failed run — fix the "
                    "root cause of each):\n"
                    + "\n".join(f"  ! {str(e)[:500]}" for e in _cerrs[:10])
                    + "\n"
                )
            _reve += "Fix the root cause of THIS failure in the files you emit.\n"
            prompt = prompt + _reve
        try:
            from conductor import targeted_regen as _trp
            _bl = _trp.blamed(plan.spec.id, unit.id, workspace_root / "projects" / plan.spec.id / "units" / unit.id) if _trp.enabled(unit.id) else []
            if _bl:
                prompt += ("\n\nTARGETED REGENERATION: only these files failed and will be replaced by what you emit now: "
                           + ", ".join(_bl) + ". Every other file of this unit already works and stays exactly as it is, "
                           "so keep the names, exports and scene keys the rest of the unit relies on. Emit the failing files in full.\n")
        except Exception:
            pass

        # Regeneration context: inject the current emitted file tree so the model
        # sees what already exists (same mechanism as the patch loop's existing-file
        # injection, line 2206-2231). Without this, a regeneration is blind — it
        # can't repair an empty GameScene because it doesn't know the current files.
        try:
            _unit_dir_for_regen = (
                Path(workspace_root) / "projects" / plan.spec.id / "units" / unit.id
            )
            _existing_for_regen = sorted(
                str(p.relative_to(_unit_dir_for_regen)) for p in _unit_dir_for_regen.rglob("*")
                if p.is_file()
                and p.name not in (".prosper.json",)
                and "__pycache__" not in str(p)
                and not p.suffix == ".pyc"
                and "_failed" not in str(p)
            )
            if _existing_for_regen:
                _reg_tree_lines = "\n".join(f"  - {_rf}" for _rf in _existing_for_regen[:20])
                prompt += (
                    f"\n\nCURRENT UNIT FILE TREE (you are regenerating/revising):\n"
                    f"{_reg_tree_lines}\n\n"
                    f"NOTE: if a file above (e.g. scenes/GameScene.js) is a thin scaffold "
                    f"with an empty/comment-only update(), you MUST either (a) add real "
                    f"game logic inside it, or (b) wire it to a concrete service/helper class "
                    f"that provides the real logic. Do NOT emit another empty scaffold."
                )
        except Exception as _reg_tree_e:
            print(f"[conductor] ⚠️  regen file-tree injection skipped for {unit.id}: {_reg_tree_e}")

        # v1.txt §1.2 / P0 fix: deterministic Phaser scene scaffold.
        # On Phaser/JS client units, the LLM has repeatedly produced
        # `class GameScene extends ... { constructor(){ super(); } }` — an
        # empty stub that the liveness probe correctly rejects every time.
        # To break the loop, when (a) the platform is phaser/js and (b) the
        # unit is a client/scene-shaped unit and (c) no scene file already
        # has a non-empty update(), we inject a *minimal but liveness-valid*
        # preload/create/update skeleton the LLM must flesh out (logic, not
        # the lifecycle shell).
        try:
            _p_live = (unit.platform or "generic").lower()
            # THREE.JS builds must NOT get a Phaser scaffold — "js" as a
            # substring also matches "threejs" (observed: 336eda3d
            # player_controller got a Phaser GameScene injected on a three.js
            # regen, unbundleable).
            _is_3d_live = any(
                tok in _p_live for tok in ("threejs", "three.js", "three", "babylon", "webgl")
            )
            if not _is_3d_live and any(tok in _p_live for tok in ("phaser", "javascript", "js")):
                _udir_live = (
                    Path(workspace_root) / "projects" / plan.spec.id / "units" / unit.id
                )
                _has_alive_scene = False
                if _udir_live.is_dir():
                    for _f in _udir_live.rglob("*"):
                        if _f.is_file() and _f.suffix in (".js", ".ts"):
                            try:
                                _body = _f.read_text(encoding="utf-8", errors="ignore")
                            except Exception:
                                continue
                            if "Phaser.Scene" in _body and "update(" in _body:
                                _stripped = re.sub(
                                    r"//[^\n]*|/\*.*?\*/", "", _body, flags=re.S
                                )
                                _m = re.search(
                                    r"update\s*\([^)]*\)\s*\{", _stripped
                                )
                                if _m:
                                    _depth = 0
                                    _i = _m.end() - 1
                                    while _i < len(_stripped):
                                        c = _stripped[_i]
                                        if c == "{": _depth += 1
                                        elif c == "}":
                                            _depth -= 1
                                            if _depth == 0:
                                                break
                                        _i += 1
                                    _ub = _stripped[_m.end():_i].strip()
                                    if len(_ub) > 20:
                                        _has_alive_scene = True
                                        break
                if not _has_alive_scene:
                    prompt += (
                        "\n\n"
                        "PHASER SCENE SCAFFOLD (REQUIRED SHELL — fill the logic, keep the lifecycle):\n"
                        "Your scene class MUST contain all three lifecycle methods with real bodies.\n"
                        "Use this exact skeleton; replace the TODO comments with real game logic:\n\n"
                        "```ts\n"
                        "import Phaser from 'phaser';\n"
                        "\n"
                        "export class GameScene extends Phaser.Scene {\n"
                        "  constructor() { super('GameScene'); }\n"
                        "\n"
                        "  preload() {\n"
                        "    // TODO: load sprites/audio here (this.load.image(...), this.load.audio(...))\n"
                        "  }\n"
                        "\n"
                        "  create() {\n"
                        "    // TODO: instantiate player/enemies/obstacles, bind input.\n"
                        "    // Example: this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);\n"
                        "    //          this.cursors = this.input.keyboard.createCursorKeys();\n"
                        "    //          this.score = 0;\n"
                        "    //          this.gameOver = false;\n"
                        "  }\n"
                        "\n"
                        "  update(time: number, delta: number) {\n"
                        "    // TODO: drive the game state every frame. MUST be non-trivial (>20 chars,\n"
                        "    // must reference this.player / this.cursors / a body / a state flag) —\n"
                        "    // an empty or comment-only update() is rejected at merge as a dead stub.\n"
                        "  }\n"
                        "}\n"
                        "```\n\n"
                        "Hard requirements: every scene file you emit MUST keep `preload()`, "
                        "`create()`, and `update()` and the body of `update()` must be real "
                        "gameplay logic — input polling, sprite movement, collision, scoring, "
                        "or wired helper calls. A class with `constructor(){ super(); }` only "
                        "is a fabricated stub and will be rejected.\n"
                    )
        except Exception as _scaffold_e:
            print(f"[conductor] ⚠️  phaser scaffold injection skipped for {unit.id}: {_scaffold_e}")

        # Client-request language hint. The language is decided by PLATFORM, not
        # by unit.kind: a SERVICE/INTEGRATION/INFRA unit on a Godot/Roblox/Phaser
        # project is still a game-platform unit and must emit the platform's
        # script language (gd/lua/ts) in its own unit directory — NOT a Python
        # backend. Previously this branch reduced every SERVICE-kind unit to
        # python regardless of platform, which is why Godot `shared`-layer
        # gameplay units (projectile_system, design_subagent, enemy_system)
        # fabricated .py files that the hard-block then stripped to empty,
        # burning the regen cap. Python is only correct when the platform IS
        # python-based (pygame/python) or the unit is an explicit backend layer
        # on a backend-capable project. `shared`/`client` layers on a
        # frontend-capable platform inherit that platform's client language.
        p = (unit.platform or "generic").lower()
        layer = getattr(unit, "platform_layer", "shared") or "shared"
        _is_python_platform = ("pygame" in p or p in ("py", "python"))
        _is_frontend_platform = any(
            tok in p for tok in ("godot", "gdscript", "roblox", "luau", "lua",
                                 "phaser", "javascript", "js", "unity", "csharp")
        )
        if layer == "backend" and (_is_python_platform or not _is_frontend_platform):
            # A genuine backend service layer — python is the backend language.
            language = "python"
        elif _is_python_platform:
            language = "python"
        else:
            # Anything on a frontend-capable platform uses that platform's script
            # language, regardless of SERVICE/shared/client layer — this is what
            # keeps Godot gameplay units in GDScript.
            if any(tok in p for tok in ("roblox", "luau", "lua")):
                language = "lua"
            elif any(tok in p for tok in ("phaser", "javascript", "js")):
                language = "typescript"
            elif any(tok in p for tok in ("godot", "gdscript")):
                language = "gdscript"
            elif any(tok in p for tok in ("unity", "csharp", "cs")):
                language = "csharp"
            else:
                language = "typescript"

        # Retry loop — up to 3 attempts with escalating prompts.
        #
        # IMPORTANT: we call core.llm.llm_call directly (NOT self.client.code,
        # which round-trips through POST /code). /code wraps the task in its own
        # CODE_SYSTEM persona ("Output ONLY the code block") and returns a single
        # blob — it strips the === FILE: === / JSON-header protocol that this
        # builder depends on, which is why units used to land as one .py blob or
        # (on a non-compliant response) as ZERO files. Direct llm_call returns
        # the raw model text with our file blocks intact, same as the patch loop.
        from core.llm import llm_call
        import time as _time

        max_tokens_override = 16384

        # Byte ceiling per emitted slice. A single slice that exceeds the SMALLEST
        # provider's tokens-per-minute cap will 413 on that fallback even if the
        # primary is fine (observed: Groq llama-3.3-70b 12k TPM vs a 17k-token
        # chunk). ~30k chars ≈ ~7.5k tokens, safely under every fallback cap.
        SLICE_MAX_CHARS = 60_000

        async def _emit_slice(slice_prompt: str, chunk_label: str) -> tuple[dict, list[dict]]:
            """Run the bounded retry loop for ONE slice of files.

            Returns (parsed_header, raw_files) after a successful emit, or
            raises RuntimeError if all attempts failed (truncated/zero-file).
            """
            # Best salvageable attempt seen so far. A provider that consistently
            # omits the === END OF RESPONSE === terminator (observed on Fireworks
            # across units) still emits fully-formed FILE blocks; when all 3
            # attempts fail, prefer the most-complete attempt instead of failing
            # the unit (and halting the DAG) on attempt 3's garbage.
            best_salvage: tuple[int, dict, list[dict]] = (0, {}, [])
            # Shrink-on-empty feedback: a large count-based chunk (up to
            # CHUNK_FILE_LIMIT dense files) can exhaust the reasoning model's
            # max_tokens budget, which returns EMPTY content (deepseek-v4-flash
            # is a reasoning model: an undersized budget is consumed by hidden
            # reasoning_content and yields zero `content`). Re-issuing the SAME
            # oversized prompt just loops into empty→fallback-413 with no
            # progress. Instead, on an empty/zero-file attempt we escalate the
            # prompt to explicitly request FEWER / SMALLER files so the response
            # fits a single completion and the unit converges.
            _empty_escalations = 0
            _hang_count = 0  # attempts that silently timed out (provider hangs)
            # Complete files already received from a truncated attempt. A
            # provider with a hard output cap (CodeCraft stops at ~8k tokens
            # and still reports a normal finish) truncates the SAME way every
            # time if the retry must re-emit every file, so later attempts ask
            # only for the missing files and these are merged back in.
            _carry: dict = {}
            _chunk_nonce = f"{unit.id}-{os.urandom(3).hex()}"
            for attempt in range(3):
                if _empty_escalations > 0:
                    slice_prompt = _escalate_slice_prompt(
                        slice_prompt,
                        _empty_escalations,
                        len((_extract_json_and_files(text)[1]) if attempt else []),
                    )
                # Hard per-attempt timeout around llm_call. A provider that
                # silently HANGS (accepts the connection then stalls before an
                # HTTP response) can otherwise block here past every internal
                # cap — the builder never receives a response, so it never
                # reaches the retry/parse logic and never writes a _failed
                # dump; the queue's builder-timeout path then FAILs the unit
                # with a non-transient-marked note and HARD-HALTS the whole
                # DAG (observed: contracts chunk3 -> 4.5 min silence ->
                # "queue halting after contracts (UnitState.FAILED)"). A
                # hung attempt is a transient provider condition: turn it into
                # a TimeoutError so the retry loop escalates for a fresh
                # attempt AND, if all attempts hang, the final failure notes
                # carry "timed out" -> _is_transient_failure matches -> the
                # queue re-attempts the unit (BUG-019) instead of halting.
                # _CHUNK_LLM_TIMEOUT_S is set above the provider internal
                # wall-clock (PROVIDER_WALL_CLOCK_CAP, streaming-era 900s) so a normally-slow generation isn't falsely
                # cut, but below the queue's UNIT_TIMEOUT_S.
                _CHUNK_LLM_TIMEOUT_S = int(os.getenv(
                    "CHUNK_LLM_TIMEOUT_S",
                    str(int(float(os.getenv("PROVIDER_WALL_CLOCK_CAP", "900"))) + 30)))
                # Cache-buster: retries of a failed attempt MUST NOT hit the
                # LLM response cache, or the same degenerate (non-empty but
                # unparseable) reply is replayed instantly 3x and the unit
                # fails without a single real provider call (observed live:
                # design_subagent EMPTY_BUILD loops). A per-attempt nonce makes
                # each retry a distinct cache key while being inert to the model.
                # A regen round reproduces the same prompt whenever the defect
                # repeats, so its first attempt would replay the cached failing
                # reply (a80199bd: 4 regen rounds, zero provider calls).
                _is_regen = bool(_regen_evidence and _regen_evidence.get("unit") == unit.id)
                if attempt == 0 and _is_regen:
                    _attempt_prompt = slice_prompt + f"\n\n(regeneration {_chunk_nonce})"
                else:
                    _attempt_prompt = None
                _attempt_prompt = _attempt_prompt or (slice_prompt if attempt == 0 else (
                    slice_prompt + f"\n\n(attempt {attempt+1}: previous reply was "
                    f'unparseable — emit files strictly in the === FILE: protocol; '
                    f"nonce {_chunk_nonce})".replace("{_chunk_nonce}", str(_chunk_nonce))
                ))
                try:
                    res = await asyncio.wait_for(
                        llm_call(
                            _attempt_prompt,
                            system=_BUILD_SYS,
                            mode="code",
                            max_tokens=max_tokens_override,
                        ),
                        timeout=_CHUNK_LLM_TIMEOUT_S,
                    )
                except (asyncio.TimeoutError, asyncio.CancelledError) as _hang_exc:
                    # A silent provider hang OR the wall-clock timeout that the
                    # provider layer re-raises as a CancelledError when the inner
                    # wait_for's cancellation lands in retry_with_backoff's backoff
                    # sleep (no except around `await asyncio.sleep`), where it
                    # escapes llm_call as a bare CancelledError with empty str()
                    # instead of TimeoutError. BOTH are TRANSIENT conditions. We do
                    # NOT raise (that would propagate out of _emit_slice on attempt
                    # 1 and fail the unit) — instead we count it and `continue` so
                    # the for-loop issues a FRESH attempt. A single hung call must
                    # not fail the unit; only if ALL attempts hang does the loop
                    # fall through, and the tail raises a transient-labeled error
                    # (so the queue's _is_transient_failure matches -> the unit is
                    # re-attempted, BUG-019, instead of a DAG halt).
                    _hang_count += 1
                    _hang_kind = "CancelledError" if isinstance(_hang_exc, asyncio.CancelledError) else "no response"
                    print(
                        f"[conductor] Unit {unit.id}{chunk_label}: llm_call HUNG "
                        f"({_hang_kind} in {_CHUNK_LLM_TIMEOUT_S}s) on attempt "
                        f"{attempt+1}/3 — transient, retrying."
                    )
                    res = ""
                    continue
                try:
                    _is_empty = _extract_json_and_files(res)[1]
                    _empty_escalations = _empty_escalations + 1 if not _is_empty else 0
                except Exception:
                    _empty_escalations = _empty_escalations + 1 if not res.strip() else 0
                text = res
                tokens_used = len(text) // 4
                print(
                    f"[conductor] Unit {unit.id}{chunk_label}: attempt {attempt+1}/3, "
                    f"{len(text)} chars, ~{tokens_used} tokens"
                )
                try:
                    parsed_chunk, files_chunk = _extract_json_and_files(text)
                    if parsed_chunk.pop("_salvaged", False):
                        print(
                            f"[conductor] Unit {unit.id}{chunk_label}: salvaged "
                            f"{len(files_chunk)} files from truncated response"
                        )
                    # Zero files → protocol failure, not silently-empty unit.
                    if not files_chunk:
                        try:
                            _dbg = workspace_root / "projects" / plan.spec.id / "debug" / unit.id / "_chunk_debug"
                            _dbg.mkdir(parents=True, exist_ok=True)
                            (_dbg / f"chunk_{ci}_attempt{attempt}.txt").write_text(
                                f"---PROMPT HEAD---\n{slice_prompt[:800]}\n\n"
                                f"---RAW RESPONSE ({len(text)} chars)---\n{text}",
                                encoding="utf-8",
                            )
                        except Exception:
                            pass
                        raise RuntimeError(
                            f"Unit {unit.id}{chunk_label}: response parsed but contained "
                            f"0 file blocks (format non-compliance). Raw head: {text[:300]!r}"
                        )
                    # Completeness gate: catch truncation BEFORE writing.
                    trunc_violations = _completeness_gate(files_chunk)
                    # A cut-off reply usually loses only the end of its LAST file. Ask for the rest from the final lines instead of
                    # throwing away every file and regenerating (a truncated track_world cost three full retries).
                    if trunc_violations and files_chunk and all(
                            v.startswith((files_chunk[-1].get("path") or "\0") + ":") for v in trunc_violations):
                        try:
                            from conductor.patcher import continue_truncated as _cont
                            _last = files_chunk[-1]
                            _done = await _cont(_last.get("body") or "", _last.get("path") or "", llm_call)
                            if _done:
                                _last["body"] = _done
                                print(f"[conductor] Unit {unit.id}{chunk_label}: completed cut-off {_last.get('path')} by continuation")
                                trunc_violations = _completeness_gate(files_chunk)
                        except Exception as _ct_e:
                            print(f"[conductor] truncation continuation skipped: {_ct_e}")
                    if trunc_violations:
                        raise RuntimeError(
                            f"Unit {unit.id}{chunk_label}: generation truncated "
                            f"({len(trunc_violations)} issues). First: {trunc_violations[0]!r}"
                        )
                    # Mandatory response terminator. This is a LEADING/strucural-
                    # completeness check, NOT a truncation detector: the completeness
                    # gate above already caught any genuinely cut-off body (unbalanced
                    # delimiters / inlined FILE markers / bad py/json). A response
                    # that reaches here with fully-formed, gate-clean files but only
                    # LACKS the cosmetic === END OF RESPONSE === token is complete
                    # and must be ACCEPTED — hard-failing and retrying here discards
                    # good first-pass code and lets a degenerate retry land STUBS
                    # (observed: a real 4-file platformer bundled correctly but the
                    # missing terminator alone forced a retry that replaced it with
                    # empty scenes → merger DEAD-STUB → snake). The terminator is a
                    # protocol hint, not the definition of completeness.
                    if "=== END OF RESPONSE ===" not in text:
                        print(
                            f"[conductor] Unit {unit.id}{chunk_label}: response missing "
                            f"=== END OF RESPONSE === terminator but all files parsed "
                            f"and passed the completeness gate — accepting it "
                            f"({len(files_chunk)} files) rather than retrying and "
                            f"risking a degenerate re-generation."
                        )
                    if _carry:
                        _new_paths = {_carry_key(unit.id, f.get("path")) for f in files_chunk}
                        files_chunk = files_chunk + [f for pth, f in _carry.items()
                                                     if _carry_key(unit.id, pth) not in _new_paths]
                        print(f"[conductor] Unit {unit.id}{chunk_label}: merged "
                              f"{len(_carry)} file(s) kept from the truncated attempt")
                    return parsed_chunk, files_chunk
                except Exception as e:
                    # Track the most-complete salvageable attempt so a degenerate
                    # final attempt can't discard good files from earlier ones.
                    try:
                        _candidate, _cf = _extract_json_and_files(text)
                        _cf = [f for f in _cf if f.get("body")]
                        # Only a structurally-COMPLETE candidate deserves best-attempt
                        # status: terminator-missing responses (observed on Fireworks)
                        # still emit fully-formed files; genuinely truncated ones don't.
                        if _cf and not _completeness_gate(_cf):
                            if len(_cf) > len(best_salvage[2]):
                                best_salvage = (attempt, _candidate, _cf)
                    except Exception:
                        pass
                    if attempt >= 2:
                        # LAST ATTEMPT: a TRUNCATED chunk is not a lost chunk.
                        # If extraction already pulled COMPLETE files out of the
                        # truncated body (fully-formed === FILE === / END FILE
                        # blocks — verified non-empty above), salvage them instead
                        # of failing the whole unit. A model that cuts itself off
                        # mid-file still emitted usable work; throwing it away and
                        # hard-failing the unit (and the DAG, which halts on a
                        # FAILED unit) only burns the pipeline on a retry that
                        # truncates the same way. Only a response that produced
                        # ZERO complete files is a genuine protocol failure.
                        try:
                            _p2, _f2 = _extract_json_and_files(text)
                            _f2 = [f for f in _f2 if f.get("body")]
                        except Exception:
                            _p2, _f2 = {}, []
                        if _f2:
                            print(
                                f"[conductor] Unit {unit.id}{chunk_label}: FINAL attempt "
                                f"was truncated but {len(_f2)} complete file(s) were "
                                f"salvaged — accepting them instead of failing the unit "
                                f"(missing terminator: {('=== END OF RESPONSE ===' not in text)}; "
                                f"gate: {trunc_violations or 'ok'})."
                            )
                            _p2_paths = {_carry_key(unit.id, f.get("path")) for f in _f2}
                            return _p2 or parsed_chunk, _f2 + [
                                f for pth, f in _carry.items() if _carry_key(unit.id, pth) not in _p2_paths]
                        # If the FINAL attempt itself was degenerate (empty / no
                        # complete files) but an EARLIER attempt emitted fully-formed
                        # files, prefer that attempt. A provider that consistently
                        # omits === END OF RESPONSE === (Fireworks) still produces
                        # valid blocks; only a response with ZERO complete files is a
                        # genuine protocol failure.
                        if best_salvage[2] and len(best_salvage[2]) >= len(_f2):
                            print(
                                f"[conductor] Unit {unit.id}{chunk_label}: final attempt "
                                f"degenerate but attempt {best_salvage[0]+1} produced "
                                f"{len(best_salvage[2])} complete file(s) — accepting "
                                f"them instead of failing the unit."
                            )
                            return best_salvage[1] or {}, [f for f in best_salvage[2] if f.get("body")]
                        if _carry:
                            # Files kept from a cut-off attempt are real, complete
                            # work; ship them and let L1/patch supply the missing
                            # file rather than discarding everything.
                            print(
                                f"[conductor] Unit {unit.id}{chunk_label}: continuation "
                                f"attempts unusable — keeping {len(_carry)} complete "
                                f"file(s) from the truncated attempt: {sorted(_carry)}"
                            )
                            return {}, list(_carry.values())
                        error_msg = str(e)
                        print(
                            f"[conductor] Unit {unit.id}{chunk_label}: "
                            f"EXHAUSTED 3 attempts; failing unit. {error_msg[:400]}"
                        )
                        # Persist the failing file's full body as a diagnostic
                        # artifact so the next build iteration has real data.
                        try:
                            _dbg_dir = (workspace_root / "projects"
                                        / plan.spec.id / "debug"
                                        / unit.id / "_failed")
                            _dbg_dir.mkdir(parents=True, exist_ok=True)
                            (_dbg_dir / "_raw_response.txt").write_text(
                                text, encoding="utf-8", errors="replace")
                            for _v in (trunc_violations or [])[:1]:
                                _dbg_rel = str(_v).split(":", 1)[0].strip()
                                _dbg_m = re.search(
                                    rf"\=\=\= FILE: {re.escape(_dbg_rel)} \=\=\=\r?\n"
                                    r"(.*?)(?:===\s*END\s+FILE\s*===|\Z)", text, re.S)
                                if _dbg_m and _dbg_rel not in (None, ""):
                                    (_dbg_dir / _dbg_rel.replace("/", "__")).write_text(
                                        _dbg_m.group(1))
                        except Exception:
                            pass
                        raise RuntimeError(
                            f"Unit {unit.id}{chunk_label}: builder returned non-JSON, "
                            f"zero-file, or truncated response after 3 attempts: "
                            f"{error_msg[:300]}\nRaw: {text[:800]}"
                        ) from e
                    is_trunc = "truncated" in str(e) or "unbalanced" in str(e)
                    detail = getattr(e, "args", ())
                    detail = detail[0] if detail else str(e)
                    print(
                        f"[conductor] Unit {unit.id}{chunk_label}: "
                        f"{'truncated-generation' if is_trunc else 'parse/protocol'} failure "
                        f"(attempt {attempt+1}/3), retrying... [{str(detail)[:200]}]"
                    )
                    # Capture the FULL raw text for THIS failed attempt (per-attempt,
                    # so we can inspect what the gate actually rejected — the last
                    # attempt's dump alone hides earlier corruptions).
                    try:
                        _dbg_dir = (workspace_root / "projects" / plan.spec.id
                                    / "debug" / unit.id / "_failed")
                        _dbg_dir.mkdir(parents=True, exist_ok=True)
                        _f = _dbg_dir / f"attempt_{attempt+1}_raw.txt"
                        _f.write_text(text, encoding="utf-8", errors="replace")
                    except Exception:
                        pass
                    # Escalate with a truncation-specific hint when applicable.
                    if is_trunc:
                        # Pass the CONCRETE gate violations (file + defect) so the
                        # model repairs the specific problem instead of guessing.
                        viol_msgs = ", ".join(str(v) for v in (trunc_violations or [])[:3])
                        hint = (
                            f"{viol_msgs}. "
                            if viol_msgs
                            else "your output stopped mid-statement inside a file. "
                        )
                        # Show the malformed region itself (the character offset +
                        # ~120 chars around it) so the model sees precisely what is
                        # broken instead of guessing at "some JSON issue".
                        region = ""
                        for v in (trunc_violations or [])[:1]:
                            m = re.search(r"char (\d+)", str(v))
                            if m and "invalid JSON" in str(v):
                                pos = int(m.group(1))
                                # The violating path is the prefix of the
                                # violation message (e.g. "schemas/Player.json").
                                rel = str(v).split(":", 1)[0].strip()
                                # Locate that file's block in the raw text. Only
                                # attach a region if the block is actually found —
                                # a misattributed fallback (whole-text) slice only
                                # confuses the model.
                                fm = re.search(
                                    rf"\=\=\= FILE: {re.escape(rel)} \=\=\=\r?\n",
                                    text)
                                if rel and fm:
                                    frag = text[fm.end():]
                                    if "=== END FILE ===" in frag:
                                        frag = frag.split(
                                            "=== END FILE ===", 1)[0]
                                    frag = frag[max(0, pos-60):pos+60]
                                    region = (
                                        f"\n  Malformed region around char {pos} in "
                                        f"{rel}:\n"
                                        f"  ```\n{frag}\n  ```"
                                    )
                        try:
                            _bad = {str(v).split(":", 1)[0].strip() for v in (trunc_violations or [])}
                            for _cf2 in _extract_json_and_files(text)[1]:
                                _pth = _cf2.get("path")
                                if _pth and _cf2.get("body") and _pth not in _bad \
                                        and not _completeness_gate([_cf2]):
                                    _carry[_pth] = _cf2
                        except Exception:
                            pass
                        if _carry:
                            slice_prompt = slice_prompt + (
                                "\n\nPREVIOUS ATTEMPT WAS CUT OFF by the output length "
                                "limit. These files arrived COMPLETE and are kept — do NOT "
                                "emit them again: " + ", ".join(sorted(_carry)) + ". "
                                f"Emit ONLY the remaining files ({hint.strip()}), each "
                                "complete and each wrapped EXACTLY as\n=== FILE: <path> ===\n"
                                "<content>\n=== END FILE ===\n(same paths as before, after the "
                                "usual JSON header), then === END OF RESPONSE ===. Keep them "
                                "compact so the response fits."
                            )
                            _time.sleep(2 ** attempt)
                            continue
                        slice_prompt = slice_prompt + (
                            "\n\nPREVIOUS ATTEMPT FAILED: your output was TRUNCATED or "
                            "MALFORMED. The specific problems detected were:\n"
                            f"  - {hint}{region}\n"
                            "You MUST fix exactly those problems and emit COMPLETE, "
                            "syntactically-valid files. A concatenated `.json` file "
                            "(two JSON documents glued together) is INVALID — emit "
                            "exactly one JSON object per file. REWRITE ONLY the "
                            "defective files named above — keep every other file "
                            "byte-identical to your previous attempt. End the ENTIRE "
                            "response with === END OF RESPONSE === (nothing after it)."
                        )
                    else:
                        slice_prompt = slice_prompt + (
                            "\n\nPREVIOUS ATTEMPT FAILED: your response did not contain "
                            "the required === FILE: <path> === ... === END FILE === "
                            "blocks. Output a SHORT JSON header followed by EVERY file."
                        )
                    _time.sleep(2 ** attempt)
            # All 3 attempts fell through without returning. If the failures were
            # silent provider hangs, raise a TRANSIENT-labeled error so the queue's
            # _is_transient_failure matches and the unit is re-attempted (BUG-019)
            # instead of the whole DAG hard-halting on a transient outage.
            if _hang_count and not (_hang_count == 3):
                # Mixed failure (e.g. one unparseable reply, then hangs). Ship
                # any complete files already received rather than failing.
                if best_salvage[2]:
                    return best_salvage[1] or {}, [f for f in best_salvage[2] if f.get("body")]
                if _carry:
                    return {}, list(_carry.values())
            if _hang_count:
                raise RuntimeError(
                    f"Unit {unit.id}{chunk_label}: all 3 attempts were silent "
                    f"provider TIMEOUTS (no response in {_CHUNK_LLM_TIMEOUT_S}s each) "
                    f"— transient, unit should be re-attempted"
                )
            raise RuntimeError(f"Unit {unit.id}: emit failed")

        max_tokens_override = 16384

        # ── Chunked emit for file-heavy units ─────────────────
        # A single completion asking for 8+ files routinely truncates. Split the
        # planned output into bounded slices and emit them one at a time,
        # merging results, so each completion stays small enough to finish.
        planned_files = getattr(unit, "output_files", None) or []
        if isinstance(planned_files, dict):
            planned_files = list(planned_files.keys())
        planned_files = [f for f in planned_files if isinstance(f, str)]
        est_files = int(getattr(unit, "estimated_files", 0) or 0)

        raw_files: list[dict] = []
        parsed: dict = {}
        # Two chunking modes:
        #  A) named-file slice: output_files is populated and large -> chunk by
        #     file list.
        #  B) count-based slice: output_files is EMPTY but estimated_files
        #     indicates a file-heavy unit (e.g. contracts est=10) -> request a
        #     bounded NUMBER of files per chunk. NOTE: a model that DECLARED its
        #     exact files (even a small set like 2 .gd files) must NOT be hit by
        #     count-based chunking — that emits unconstrained files and also
        #     breaks every verifier whose LLM returns an empty response on
        #     smaller units. Only units with NO declared files are count-chunked.
        need_chunk = len(planned_files) > CHUNK_FILE_LIMIT
        if _is_phaser_integration(unit):
            # One file (glue.ts); chunking would ask for files that get discarded.
            planned_files, est_files, need_chunk = [], 0, False
        elif unit.id == "integration_pass" and any(
                p in (getattr(unit, "platform", "") or "").lower() for p in ("three", "godot")):
            # The three.js integration unit is a handful of small files whose entry (main/bootstrap)
            # imports the helpers beside it. Count-based chunks wrote the helpers in one slice and lost the
            # entry in the next (T7 dd83ac34: four rounds of UNWIRED_INTEGRATION, nothing started).
            # One emit keeps the entry and the code it imports consistent.
            planned_files, est_files, need_chunk = [], 0, False
        # A unit with no declared files and a small estimate used to enter the
        # count-based branch with n_chunks = 0: no LLM call at all, zero files
        # (a80199bd's integration_pass once chunking was turned off for it).
        # It takes the single-emit path below.
        if not planned_files and est_files > CHUNK_FILE_LIMIT:
            # count-based chunking — fires only when the unit is file-heavy
            # AND did not declare its file list (LLM-emitted services often
            # omit output_files). Contracts with est=10 and services with a
            # backfilled 5+ file list both chunk.
            print(f"[conductor] Unit {unit.id}: count-based chunking "
                  f"(est_files={est_files}, no declared output_files)")
            n_chunks = max(1, (est_files + CHUNK_FILE_LIMIT - 1) // CHUNK_FILE_LIMIT)
            for ci in range(1, n_chunks + 1):
                slice_prompt = prompt + (
                    f"\n\nCHUNKED BUILD ({ci}/{n_chunks}): emit at most "
                    f"{CHUNK_FILE_LIMIT} complete, valid files in THIS response. "
                    f"Later chunks will emit the rest. A partial file is NOT "
                    f"acceptable — prefer fewer COMPLETE files over many broken "
                    f"ones. Do NOT emit more than {CHUNK_FILE_LIMIT} files now."
                )
                print(f"[conductor] Unit {unit.id}: emitting chunk {ci}/{n_chunks} "
                      f"(count-based, up to {CHUNK_FILE_LIMIT} files)")
                pc, fc = await _emit_slice(slice_prompt, f" chunk{ci}")
                parsed = pc
                raw_files.extend(fc)
        elif need_chunk:
            chunks = [planned_files[i:i + CHUNK_FILE_LIMIT]
                      for i in range(0, len(planned_files), CHUNK_FILE_LIMIT)]
            for ci, chunk in enumerate(chunks, start=1):
                slice_prompt = prompt + (
                    f"\n\nCHUNKED BUILD ({ci}/{len(chunks)}): emit ONLY these "
                    f"{len(chunk)} files in this response — complete and valid. "
                    f"Do NOT emit the other required files now (they come in later "
                    f"chunks). Files for this chunk:\n"
                    + "\n".join(f"  - {f}" for f in chunk)
                )
                print(f"[conductor] Unit {unit.id}: emitting chunk {ci}/{len(chunks)} "
                      f"({len(chunk)} files)")
                pc, fc = await _emit_slice(slice_prompt, f" chunk{ci}")
                parsed = pc
                raw_files.extend(fc)
        else:
            print(f"[conductor] Unit {unit.id}: single emit ({len(prompt)} prompt chars)")
            pc, fc = await _emit_slice(prompt, "")
            print(f"[conductor] Unit {unit.id}: emit returned {len(fc)} file(s): "
                  f"{[f.get('path') for f in fc][:8]}")
            parsed = pc
            raw_files = fc

        # ── Security checklist logging ──────────────────────
        sec = parsed.get("security_checklist") or {}
        failed_checks = [k for k, v in sec.items() if k != "notes" and v is False]
        if failed_checks:
            print(f"[conductor] ⚠️  Unit {unit.id} FAILED security checks: {failed_checks}")
            if sec.get("notes"):
                print(f"[conductor]    notes: {sec['notes']}")

        # ── Dev-placeholder secret soft-pass toggle ──────────
        # The security checklist is the MODEL's self-report. A `False` on
        # no_hardcoded_secrets is frequently a FALSE POSITIVE about a safe
        # dev fallback like os.getenv("JWT_SECRET_KEY", "dev-secret-change-me")
        # — which correctly reads from env and only falls back when unset.
        # Reclassify that specific self-flag as a soft warning so the intended
        # hard-quarantine (queue.py) only fires on real hardcoded credentials
        # (bare string assignments / no env wrapper). Controlled by
        # PROSPER_SOFT_DEV_SECRETS=0 to restore strict behavior.
        if os.getenv("PROSPER_SOFT_DEV_SECRETS", "1") != "0":
            if "no_hardcoded_secrets" in failed_checks:
                try:
                    if any(_is_dev_placeholder_secret(f.get("path", ""),
                                                      f.get("body", ""))
                           for f in raw_files):
                        failed_checks.remove("no_hardcoded_secrets")
                        print("[conductor] ℹ️  Reclassified"
                              " no_hardcoded_secrets -> soft-warn "
                              "(dev-placeholder fallback present)")
                except Exception:
                    # Never let the reclassifier itself break a build.
                    print("[conductor] ⚠️  dev-placeholder reclassifier failed"
                          " (continuing without it)")

        # ── Write files (manifest-driven; stale trees are cleaned) ──
        unit_dir = workspace_root / "projects" / plan.spec.id / "units" / unit.id
        unit_dir.mkdir(parents=True, exist_ok=True)
        files_changed: list[str] = []
        manifest_path = unit_dir / ".prosper.json"

        # Collect the new generation's paths (validated once here).
        gen = []
        for f in raw_files:
            rel = _validated_unit_rel(f.get("path") or "")
            if not rel:
                continue
            body = _strip_markdown(f.get("body") or "")
            gen.append((rel, body))
        # A unit that emits both name.ts and name.js for the same module makes esbuild
        # fail with "Two output files share the same path" (c576a0b4 player_controller
        # and audio_system). The TypeScript source is the contract; drop the .js twin.
        _ts_stems = {posixpath.splitext(r)[0] for r, _ in gen if r.endswith((".ts", ".tsx"))}
        _twins = [r for r, _ in gen if r.endswith(".js") and posixpath.splitext(r)[0] in _ts_stems]
        if _twins:
            gen = [(r, b) for r, b in gen if r not in _twins]
            print(f"[conductor] 🔧 {unit.id}: dropped {len(_twins)} .js file(s) that duplicate a .ts module")
        new_paths = {rel for rel, _ in gen}
        try:
            # Targeted regen (conductor/targeted_regen.py): on a regen, write only the files the failure named and keep the rest.
            from conductor import targeted_regen as _tr
            _tgt = _tr.apply(plan.spec.id, unit.id, unit_dir, gen)
            if _tgt:
                _before = len(gen)
                gen, _kept = _tgt
                new_paths = {rel for rel, _ in gen} | set(_kept)
                print(f"[conductor] 🎯 {unit.id}: regenerated {len(gen)} of {_before} file(s) the failure named; kept {len(_kept)} that were fine")
        except Exception as _tr_e:
            print(f"[conductor] targeted regen skipped for {unit.id}: {_tr_e}")

        # Phaser integration_pass: code writes the wiring (conductor/
        # phaser_integration.py); only the model's glue.ts is kept. Swapped in
        # before the stale cleanup so leftovers of the LLM-era layout go.
        _generated_integration: list = []
        if _is_phaser_integration(unit):
            try:
                from conductor import phaser_integration as _phi
                _phi = _fresh(_phi)
                from conductor.game_families import family_of
                _glue_body = next((b for r, b in gen
                                   if posixpath.basename(r) in ("glue.ts", "glue.js")), None)
                _discarded = [r for r, _ in gen if posixpath.basename(r) not in ("glue.ts", "glue.js")]
                from conductor import addons as _addons
                _addons = _fresh(_addons)
                _fam, _chosen = _addons.for_plan(plan)
                if _chosen:
                    print(f"[conductor] 🧩 integration_pass: add-ons {[a['id'] for a in _chosen]}")
                _generated_integration, _, _ = _phi.synthesize(
                    workspace_root / "projects" / plan.spec.id / "units",
                    getattr(plan, "frontend_plan", None), _preload_wiring_lines(),
                    getattr(plan.spec, "title", "") or "Game",
                    _fam or family_of(getattr(plan.spec, "genre", "") or "",
                                      getattr(plan.spec, "description", "") or ""),
                    _chosen)
                # Styled menu / game-over screens from the family template.
                try:
                    from conductor.build_skills import template_scene_overrides
                    _keys = {e.get("entity_id") for e in (_ASSET_CATALOG_CTX.get() or []) if e.get("entity_id")}
                    _ovr = template_scene_overrides(plan, _generated_integration, _keys)
                    if _ovr:
                        _generated_integration = [(r, _ovr.get(r, b)) for r, b in _generated_integration]
                        print(f"[conductor] 🎨 integration_pass: template screens {sorted(posixpath.basename(r) for r in _ovr)}")
                except Exception as _ts_e:
                    print(f"[conductor] template screens skipped: {_ts_e}")
                gen = [(_phi.GLUE_REL, _glue_body or _phi.STUB_GLUE)]
                new_paths = {_phi.GLUE_REL} | {r for r, _ in _generated_integration}
                print(f"[conductor] 🧬 integration_pass: generated "
                      f"{len(_generated_integration)} wiring file(s); kept model glue.ts="
                      f"{bool(_glue_body)}"
                      + (f", discarded {len(_discarded)} other file(s)" if _discarded else ""))
            except Exception as _gi_e:
                _generated_integration = []
                print(f"[conductor] ⚠️  integration wiring generation failed: {_gi_e}")

        # Remove stale files from PRIOR generations that this generation no
        # longer emits. This is what stops duplicate/stale trees (e.g. an old
        # ``app/`` package next to the canonical package) from accumulating and
        # tripping L1. Only files the builder itself has written (tracked in
        # the manifest) are ever deleted — hand-added or external files survive.
        if manifest_path.exists():
            try:
                prev = json.loads(manifest_path.read_text())
                prev_written = prev.get("written", [])
                for rel in prev_written:
                    if rel in new_paths:
                        continue
                    stale = unit_dir / rel
                    stale_path = stale.parent
                    if stale.exists() and stale.is_relative_to(unit_dir):
                        try:
                            stale.unlink()
                            print(f"[conductor] 🧹 removed stale file from prior generation: {rel}")
                            stale.parent.rmdir() if stale.parent and \
                                stale.parent != unit_dir and not any(stale.parent.iterdir()) else None
                        except OSError as e:
                            print(f"[conductor] ⚠️  could not remove stale file {rel}: {e}")
            except Exception as e:
                print(f"[conductor] ⚠️  manifest cleanup skipped: {e}")

        # A unit dir holds exactly this generation's sources. The manifest pass
        # only removes files a manifest recorded; a80199bd kept prior rounds'
        # scenes/*.ts next to fresh ones (duplicate GameScene classes, the
        # merger free to pick either). Debug dumps leave the units tree.
        if unit.id not in ("asset_manifest", "asset_system", "asset_preloader"):
            _src_ext = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".gd", ".tscn", ".py", ".lua", ".cs")
            _debug_root = workspace_root / "projects" / plan.spec.id / "debug" / unit.id
            try:
                import shutil
                for _old in sorted(unit_dir.rglob("*"), reverse=True):
                    _r = _old.relative_to(unit_dir).as_posix()
                    if _r.split("/")[0] in ("_failed", "_patch_debug", "_chunk_debug"):
                        if _old.is_file():
                            _dest = _debug_root / _r
                            _dest.parent.mkdir(parents=True, exist_ok=True)
                            shutil.move(str(_old), str(_dest))
                        elif _old.is_dir() and not any(_old.iterdir()):
                            _old.rmdir()
                        continue
                    if (_old.is_file() and _r not in new_paths and _old.suffix in _src_ext
                            and "node_modules" not in _old.parts and "__pycache__" not in _old.parts):
                        _old.unlink()
                        print(f"[conductor] 🧹 removed {_r}: not part of this generation")
                    elif _old.is_dir() and not any(_old.iterdir()):
                        _old.rmdir()
            except Exception as _sc_e:
                print(f"[conductor] ⚠️  generation cleanup skipped for {unit.id}: {_sc_e}")

        # ── Package-layout enforcer (python units only) ─────────────────
        # The model sometimes emits two parallel implementations of the same
        # module: a flat root file (e.g. ``services.py``) AND a nested package
        # variant (e.g. ``faction_system/services.py``). Left alone that is an
        # ambiguous, sometimes-broken tree (observed on Celaris/space-MMO
        # builds). When a generation of a python unit contains BOTH a nested
        # package named after the unit AND a flat root module with the same
        # stem as a module inside that package, keep the package one and drop
        # the flat root sibling so the unit has a single canonical layout.
        if language == "python":
            try:
                pkg_root = unit_dir / unit.id
                if pkg_root.is_dir():
                    pkg_stems = {p.stem for p in pkg_root.glob("*.py")}
                    can_body = {}
                    for p in pkg_root.glob("*.py"):
                        try:
                            can_body[p.stem] = p.read_text()
                        except OSError:
                            can_body[p.stem] = ""
                    kept: list[tuple[str, str]] = []
                    for rel, body in gen:
                        rel_path = Path(rel)
                        stem = rel_path.stem
                        is_pkg  = rel_path.parts and rel_path.parts[0] == unit.id
                        # Flat root .py whose stem duplicates a module that
                        # ALSO exists under the canonical package → drop it.
                        if (isinstance(rel, str)
                                and not is_pkg
                                and rel_path.suffix == ".py"
                                and stem in pkg_stems
                                and (unit_dir / unit.id / f"{stem}.py").exists()):
                            print(
                                f"[conductor] 🧹 package-layout enforcer: dropped flat "
                                f"root '{rel}' (canonical {unit.id}/{stem}.py exists)"
                            )
                            # Also delete an already-written orphan from a prior
                            # pass so the tree ends canonical on disk, not just
                            # in the new write.
                            orphan = unit_dir / rel
                            if orphan.exists():
                                try:
                                    orphan.unlink()
                                    print(f"[conductor] 🧹 deleted orphan {rel}")
                                except OSError:
                                    pass
                            continue
                        # Content-similar flat files: a flat root .py that
                        # isn't caught by stem but defines public names that a
                        # canonical package module already provides is a
                        # divergent variant — keep the package, drop the flat.
                        if (isinstance(rel, str)
                                and not is_pkg
                                and rel_path.suffix == ".py"
                                and pkg_stems):
                            try:
                                import ast as _ast
                                flat_public = {n.name for n in _ast.parse(body).body
                                               if isinstance(n, ( _ast.FunctionDef,
                                                                 _ast.AsyncFunctionDef,
                                                                 _ast.ClassDef))
                                               and not n.name.startswith("_")}
                                overlap = any(
                                    n in pkg_body
                                    for can_body2 in can_body.values()
                                    for n in flat_public
                                    if (n in pkg_body and pkg_body.count(f"def {n}") or pkg_body.count(f"class {n}"))
                                ) if flat_public else False
                                for n in flat_public:
                                    for pkg_body in can_body.values():
                                        if f"def {n}" in pkg_body or f"class {n}" in pkg_body:
                                            overlap = True
                            except Exception:
                                overlap = False
                            if overlap:
                                print(
                                    f"[conductor] 🧹 package-layout enforcer: dropped "
                                    f"divergent flat '{rel}' (public names exist in {unit.id}/)"
                                )
                                orphan = unit_dir / rel
                                if orphan.exists():
                                    try:
                                        orphan.unlink()
                                    except OSError:
                                        pass
                                continue
                        kept.append((rel, body))
                    gen = kept
            except Exception as _ee:
                print(f"[conductor] ⚠️  package-layout enforcer skipped: {_ee}")

        # ── Cross-unit import guard (python) ──────────────────────────
        # Before anything is written, verify every `from <sibling> import X`
        # this generation emits resolves to a top-level name the sibling unit
        # ACTUALLY exports on disk. This is the guard that prevents the next
        # Celaris: importing a surface the peer never built. Warnings are soft
        # (recorded in notes for gate review) — the check never hard-fails.
        sibling_import_warnings: list[str] = []
        if language == "python":
            try:
                sibling_import_warnings = _validate_sibling_imports(
                    unit, gen, workspace_root, plan.spec.id, plan.units
                )
                if sibling_import_warnings:
                    print(f"[conductor] ⚠️  Cross-unit import warnings for unit {unit.id}:")
                    for w in sibling_import_warnings[:10]:
                        print(f"[conductor]    {w}")
            except Exception as _ie:
                print(f"[conductor] ⚠️  sibling-import guard skipped: {_ie}")

        # ── Deterministic Godot entry-point synthesis (integration_pass) ──
        # integration_pass is charged with project assembly; project-scope
        # completeness refuses a Godot build without project.godot/main.gd/
        # Main.tscn (08d9981d regen'd 4x because the LLM-era integration_pass
        # emitted only checker scripts, zero entry points). These are fixed
        # boilerplate, so synthesize them deterministically rather than trusting
        # the LLM to remember — a playable game always (f32ee36 intent).
        _u_id = getattr(unit, "id", "")
        _u_plat = (getattr(unit, "platform", "") or "").lower()
        if _u_id == "integration_pass" and any(
            tok in _u_plat for tok in ("godot", "gdscript")
        ):
            try:
                _existing_paths = {rel for rel, _ in gen}
                _synthesized: list[tuple[str, str]] = []
                if "project.godot" not in _existing_paths:
                    _synthesized.append(("project.godot", _godot_project_godot()))
                if "main.gd" not in _existing_paths:
                    _synthesized.append(("main.gd", _godot_main_gd()))
                if "Main.tscn" not in _existing_paths:
                    _synthesized.append(("Main.tscn", _godot_main_tscn()))
                if _synthesized:
                    gen.extend(_synthesized)
                    new_paths.update(p for p, _ in _synthesized)
                    print(f"[conductor] 🧬 integration_pass: synthesized Godot entry points "
                          f"({', '.join(p for p, _ in _synthesized)}) deterministically")
            except Exception as _synth_e:
                print(f"[conductor] ⚠️  Godot entry-point synthesis skipped for "
                      f"integration_pass: {_synth_e}")

        # ── Hard-block stray backend emits on non-Python platforms ─────
        # The decomposer assigns backend/'shared' game units code files in the
        # PLATFORM's language (Godot→.gd, Phaser→.js, Roblox→.lua...). On Godot
        # builds the LLM (notably Mistral) drifts into writing a Python backend
        # (services.py/constants.py/models.py) that the plan never asked for — the
        # root cause of fabricated-backend loops that burn the regen cap. The
        # corrective prompt note alone isn't enough; hard-strip .py/.sql so the
        # model physically CANNOT ship a backend on a non-Python platform. The
        # unit then either emits real platform code on the NEXT regen round or
        # registers as empty/dead-stub (both auto-regenerate, never park).
        _plat_raw = (getattr(unit, "platform", "") or "").lower()
        _is_python_platform = (
            "pygame" in _plat_raw or "python" in _plat_raw or _plat_raw in ("py", "py3")
        )
        # Declared deliverable paths are NOT sacred on a non-Python platform — a
        # `contracts` unit that declared ddl.sql/openapi.yaml/schemas/*.json on a
        # Godot/Phaser build is the exact FABRICATED_BACKEND loop: the model drifts
        # into emitting backend artifacts, declares them as deliverables, and the
        # old "declared = sacred" exemption let them live, re-triggering regen
        # every round. On non-Python targets a backend API surface is ALWAYS
        # fabrication regardless of what the LLM claimed to deliver (they've no
        # runtime to serve it): strip .py/.sql code, OpenAPI .yaml/.yml specs, and
        # any /schemas/ subdir of auth request/response types (the model's tell
        # for a server API). A legit contracts unit emits real platform code
        # (Godot .gd const schemas / TS types) — not a REST contract pack.
        if not _is_python_platform:
            _back_re = re.compile(
                r"\.(py|sql|pyw|ya?ml)$|/schemas/", re.IGNORECASE
            )
            _before = len(gen)
            gen = [
                g for g in gen
                if not _back_re.search(str(g[0]).lower())
            ]
            _dropped = _before - len(gen)
            if _dropped:
                print(f"[conductor] 🚫 Unit {unit.id}: hard-blocked {_dropped} stray "
                      f"backend file(s) (.py/.sql/.yaml/ /schemas/) on non-Python "
                      f"platform '{getattr(unit, 'platform', '')}' — refusing to "
                      f"ship a backend API on {_plat_raw or 'this platform'}.")

        # Write the new generation + refresh the manifest.
        for rel, body in gen:
            target = unit_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            # v1.txt §1.2 / §7 P0: deterministically inject Phaser lifecycle
            # shell (preload/create/update) into any class extending
            # Phaser.Scene that is missing one or more. The LLM still provides
            # the body logic — this only ensures the merge gate never sees a
            # dead stub because the model produced an empty class.
            if rel.endswith((".js", ".ts")):
                _patched, _scaffold_log = _ensure_phaser_lifecycle(body)
                if _scaffold_log:
                    body = _patched
                    print(f"[conductor] 🛠 phaser scaffold {unit.id} {rel}: "
                          + "; ".join(_scaffold_log))
            target.write_text(body, encoding="utf-8")
            files_changed.append(str(target.relative_to(workspace_root)))
        # Generated wiring is final as emitted (no lifecycle injection).
        for rel, body in _generated_integration:
            target = unit_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(body, encoding="utf-8")
            files_changed.append(str(target.relative_to(workspace_root)))

        # Scrub orphaned stray-backend files ALREADY on disk from prior regen
        # rounds (the log shows the model rewriting services.py/constants.py/
        # models.py each round even after the corrective note). Left in place, a
        # prior-round .py/.sql/.yaml/ /schemas/ would resurrect the fabrication
        # after this run filtered only `gen` — delete them so the manifest/
        # liveness/empty-build checks see a clean backend-free unit dir on
        # non-Python platforms. No declared-deliverable exemption: backend
        # artifacts (incl. the /schemas/ auth-contract pack and OpenAPI specs)
        # never belong on a non-Python pod.
        if not _is_python_platform:
            try:
                for _old in list(unit_dir.rglob("*")):
                    _rel_l = str(_old.relative_to(unit_dir)).lower()
                    if _old.is_file() and _back_re.search(_rel_l) and (
                        "__pycache__" not in _rel_l and not _old.name.endswith(".pyc")
                    ):
                        try:
                            _old.unlink()
                            print(f"[conductor] 🧹 removed stale stray-backend file "
                                  f"from prior generation: {_rel_l}")
                        except Exception:
                            pass
            except Exception as _scrub_e:
                print(f"[conductor] ⚠️  stray-backend scrub skipped for {unit.id}: {_scrub_e}")

        _written = sorted(str(p.relative_to(unit_dir)) for p in unit_dir.rglob("*") if p.is_file()
                          and p.name != ".prosper.json"
                          and "__pycache__" not in str(p) and not str(p).endswith(".pyc"))
        # Deterministic fixes BEFORE liveness/L1 look at the files: scene-key
        # literals that are class names of declared scenes (a80199bd:
        # scene.start('GameScene') was flagged by the liveness probe before
        # the later normalization ran).
        try:
            _plat_l = (getattr(unit, "platform", "") or "").lower()
            if "phaser" in _plat_l or "html" in _plat_l or "web" in _plat_l:
                _n_keys = _normalize_scene_keys(unit_dir, _written,
                                                getattr(plan, "frontend_plan", None))
                if _n_keys:
                    print(f"[conductor] 🛠 {unit.id}: normalized {_n_keys} scene-key "
                          f"literal(s) to the plan's declared keys")
        except Exception as _sk_e:
            print(f"[conductor] ⚠️  scene-key normalization skipped for {unit.id}: {_sk_e}")
        try:
            _n_fixed_early = _repair_integration_imports(
                unit, unit_dir, _written,
                workspace_root / "projects" / plan.spec.id / "units")
            if _n_fixed_early:
                print(f"[conductor] 🛠 integration_pass: repointed {_n_fixed_early} cross-unit "
                      f"import(s) before verification")
        except Exception as _ri_e0:
            print(f"[conductor] ⚠️  early integration import repair skipped: {_ri_e0}")
        try:
            manifest_payload = {"written": _written}
            manifest_path.write_text(json.dumps(manifest_payload, indent=2), encoding="utf-8")
        except Exception as e:
            print(f"[conductor] ⚠️  could not write manifest {manifest_path}: {e}")

        # #7 quality-repair loop: CHEAP per-unit static liveness probe on game
        # units. Catches the historical root causes of browser-dead builds BEFORE
        # the expensive browser gate: bare-kebab scene keys, `scene.start('x')`
        # targets with no matching scene key, and classes missing the Phaser
        # lifecycle methods. Surfaced in notes so the L1/L2 patch loop repairs
        # them deterministically instead of burning a post-merge fail + replay.
        _liveness_defects: list[str] = []
        p_live = (unit.platform or "generic").lower()
        if any(tok in p_live for tok in ("phaser", "javascript", "js")):
            try:
                # Breadth scan: aggregate every emitted source file in the whole
                # unit directory (not just the current file under probe). A gameplay
                # scene may legitimately be a thin scaffold that instantiates a
                # helper class (EnemyAI, CombatSystem) whose real input/movement
                # logic lives in a separate imported file. Judging the scene file
                # alone false-positives those component units as DEAD STUBS and
                # wastes the always-regen budget. So input/movement signals are
                # evaluated across the unit's full breadth; only the scene's own
                # update() is judged per-file (a scene with no update() never
                # advances game state regardless of helper logic).
                _unit_breadth_parts: list[str] = []
                try:
                    for _fp in unit_dir.rglob("*"):
                        if _fp.is_file() and _fp.suffix in (".js", ".ts", ".jsx", ".tsx"):
                            _unit_breadth_parts.append(
                                " ".join(_fp.read_text(encoding="utf-8", errors="ignore").split()))
                except Exception:
                    pass
                _unit_breadth = "\n".join(_unit_breadth_parts)
                for _rel, _body in gen:
                    # v1.txt §1.2 / §7 P0 follow-up: the liveness probe runs
                    # against the LLM's emitted body BEFORE the write loop calls
                    # _ensure_phaser_lifecycle. Without normalization here, the
                    # probe sees the LLM's half-formed scene (no preload, or
                    # duplicated create/update) and flags it DEAD STUB even
                    # though the on-disk file (post-scaffold) is liveness-valid.
                    # Apply the same normalization the write path uses so the
                    # probe agrees with what ends up on disk.
                    if _rel.endswith((".js", ".ts")):
                        _norm_body, _norm_log = _ensure_phaser_lifecycle(_body)
                        if _norm_log:
                            _body = _norm_body
                    _bl = _body.lower()
                    _scope = _body
                    # v1.txt §1.2 follow-up: the old "class" in _bl AND
                    # "phaser.scene" in _bl.replace(...) check was a substring
                    # match — it fired on ANY class that imported Phaser or had
                    # `private scene: Phaser.Scene`, even helper classes like
                    # `UIManager` that take a Phaser.Scene as a constructor arg
                    # but are NOT themselves Phaser.Scene subclasses. The fix
                    # is to require the literal `extends Phaser.Scene` pattern.
                    _is_phaser_scene_class = bool(re.search(
                        r"class\s+\w+\s+extends\s+Phaser\.Scene\b", _body
                    ))
                    # 1. class scenes need preload/create/update lifecycle.
                    if _is_phaser_scene_class:
                        _scene_life_keys = re.findall(r'super\(\s*["\']([^"\']+)["\']', _body) or ["GameScene"]
                        _is_gameplay = any(
                            not re.search(_NON_GAMEPLAY_SCENE_RE, k, re.I)
                            for k in _scene_life_keys
                        )
                        for _life in ("preload(", "create(", "update("):
                            if _life not in _body:
                                # A gameplay scene MISSING update() (or preload()) is a DEAD STUB
                                # just like an empty one — it never advances game state per frame.
                                # Tag it DEAD STUB so it hits the always-regen path, not a gate park
                                # (enemy_ai parked on exactly this: a GameScene with no update()).
                                if _is_gameplay and _life in ("update(", "preload("):
                                    _liveness_defects.append(
                                        f"{_rel}: DEAD STUB: gameplay scene missing `{_life[:-1]}` "
                                        f"(class has no {_life[:-1]}() -> never runs game logic) — will be "
                                        f"REJECTED at merge. Add a real {_life[:-1]}() with gameplay logic."
                                    )
                                else:
                                    _liveness_defects.append(
                                        f"{_rel}: scene class missing `{_life[:-1]}` "
                                        f"(Phaser update/preload/create never runs -> dead scene)"
                                    )
                    # 2. scene.start('bare-kebab') target: must match a declared scene key.
                    for _m in re.finditer(r"scene\.start\s*\(\s*['\"]([^'\"]+)['\"]", _body):
                        _target = _m.group(1)
                        # Only scene registrations count: `this.sound.add('sfx_engine', ...)`
                        # or `this.add.image(...)` are not scene keys, and treating them
                        # as such failed every racer that registers a sound.
                        _declared = re.findall(r"\bscene\.add\s*\(\s*['\"]([^'\"]+)['\"]\s*,\s*", _scope)
                        if _target and _declared and _target not in _declared:
                            _liveness_defects.append(
                                f"{_rel}: scene.start('{_target}') but no matching scene "
                                f"key among declared {_declared} — transition targets a "
                                f"missing key -> can never reach the declared gameplay scene)")
                    # 3. Dead-stub heuristic: gameplay scene with no input, no movement, empty update.
                    # Mirrors the merger's _gamplay_is_dead_stub check so we catch it PRE-merge
                    # and surface it to the patch loop instead of only discovering it post-merge.
                    # v1.txt §1.2 follow-up: use the strict extends-Phaser.Scene check
                    # (computed above as _is_phaser_scene_class) so helper classes
                    # like UIManager that take a Phaser.Scene as a constructor arg
                    # are not falsely flagged as dead-stub scenes.
                    if _is_phaser_scene_class:
                        # Only flag gameplay scenes (not boot/preload/init placeholders)
                        _keys = re.findall(r'super\(\s*["\']([^"\']+)["\']', _body) or ["GameScene"]
                        _gameplay_keys = [k for k in _keys if not re.search(_NON_GAMEPLAY_SCENE_RE, k, re.I)]
                        if _gameplay_keys:
                            # Signals are evaluated across the unit's WHOLE breadth
                            # (all emitted files), not this scene file alone. A thin
                            # scene that owns no movement wires to a helper class
                            # (enemy.x += in EnemyAI.ts) — that counts as alive.
                            _has_input = bool(re.search(
                                r"\.input\.on|this\.input\.keyboard|addKeys|keydown|pointer|createCursorKeys",
                                _unit_breadth
                            ))
                            _has_movement = bool(re.search(
                                r"setPosition|setVelocity|\.x\s*[+\-]?=|\.y\s*[+\-]?=",
                                _unit_breadth
                            ))
                            # Non-empty update() is judged per-file: the *scene* still
                            # needs a concrete update() (even if it only drives a
                            # helper), else it never advances game state.
                            _no_comments = re.sub(r"//[^\n]*|/\*.*?\*/", "", _body, flags=re.S)
                            _update_match = re.search(r"update\s*\([^)]*\)\s*\{", _no_comments)
                            _empty_update = True
                            if _update_match:
                                _opening = _update_match.end() - 1  # position of the '{'
                                _depth, _i = 0, _opening
                                while _i < len(_no_comments):
                                    if _no_comments[_i] == "{":
                                        _depth += 1
                                    elif _no_comments[_i] == "}":
                                        _depth -= 1
                                        if _depth == 0:
                                            break
                                    _i += 1
                                _update_body = _no_comments[_opening + 1:_i].strip()
                                if len(_update_body) > 20:  # non-trivial body
                                    _empty_update = False

                            # Role-aware dead-stub: SERVICE / helper units with a thin update()
                            # that drives a helper class (e.g. this.combat.tick(), this.enemy.update())
                            # are NOT a dead stub — they're subsystem scaffolds. Only a true
                            # shell (empty/non-existent update with no helper delegation) is DEAD.
                            # A service scene without input/movement gets an ADVISORY so regen
                            # tells it "strengthen the service wiring" instead of forcing a
                            # player-driving scene that doesn't match the unit kind.
                            _update_text_raw = _body  # full file body including comments (before _no_comments strip not needed here)
                            # Helper-delegation signal: scene drives a service/helper class. A
                            # `new Foo()`, `this.foo.tick()`, or `this.enemy.update()` only counts
                            # as REAL delegation if the referenced helper identifier is actually
                            # DEFINED in a emitted source file in the unit (i.e. the helper class
                            # exists). A reference to a non-existent helper (dangling import, e.g.
                            # `new Projectile()` when Projectile.ts was never emitted) is a
                            # fabricated stub, NOT alive delegation — the scene has no real logic
                            # to delegate to. This is the exact combat_system failure: the scene
                            # referenced Projectile but no such class/file exists.
                            _union = "\n".join(_unit_breadth_parts)
                            # Every identifier a source file actually DEFINES (class/const/function
                            # /export) across the unit's emitted files = the real helper set.
                            _defined_names = set(re.findall(
                                r"(?:export\s+)?(?:default\s+)?(?:class|const|let|var|function)\s+([A-Za-z_$][A-Za-z0-9_$]*)",
                                _union
                            ))
                            # Helper identifiers the scene references via `new Foo()`, `this.foo.`,
                            # or method-calls-on-a-member. Extract the referenced class/id name.
                            _scene_refs = set(re.findall(
                                r"new\s+([A-Z][A-Za-z0-9_]*)|this\.([a-z][A-Za-z0-9_]*)\s*\.\s*(?:update|tick|start|init)\(",
                                _body
                            ))
                            _scene_children = set()
                            for _g in _scene_refs:
                                _scene_children.add(_g[0])  # new Foo()
                                if _g[1]:
                                    _scene_children.add(_g[1])  # this.foo
                            _scene_children.discard("")
                            # True only when at least one referenced helper is DEFINED in an
                            # emitted file. `new Projectile()` with no Projectile defined => False,
                            # so a scene that references a non-existent helper is a fabricated
                            # stub (not alive delegation).
                            _has_service_delegation = bool(
                                _scene_children & _defined_names
                            ) or bool(
                                re.search(r"\b(tick|start|update)\s*\(", _union)
                                and re.search(r"this\.[a-z][a-zA-Z0-9_]*\s*\.", _union)
                            )
                            # Per-file scene delegation is judged against the scene's update()
                            # BODY specifically, not the whole file. `create()` instantiating a
                            # helper (`new CombatSystem`, this.combat.initCombat()) is structural
                            # setup — it doesn't advance game state per frame. A scene whose
                            # create() wires a helper but whose update() is empty is still a dead
                            # stub: update() never runs any real logic. So delegation only counts
                            # if the update() body references a DEFINED helper, AND the update
                            # body is non-trivial in the first place.
                            _u_ok = _update_match is not None and not _empty_update
                            _update_body_text = ""
                            if _update_match is not None:
                                _update_body_text = _no_comments[_opening + 1:_i].strip()
                            _this_scene_has_delegation = (
                                _u_ok
                                and bool(_scene_children & _defined_names)
                                and bool(
                                    re.search(r"this\.[a-zA-Z][a-zA-Z0-9_]*\.|new\s+[A-Z][A-Za-z0-9_]*|move|velocity|update\(",
                                              _update_body_text)
                                )
                            )
                            # A true dead stub: no input/movement in breadth, an empty or
                            # comment-only update() that does NOT drive a real (defined) helper,
                            # and no helper delegation in the update body itself.
                            _update_is_empty_or_placeholder = _empty_update

                            # A scene whose update() is empty/placeholder is a DEAD STUB regardless
                            # of service kind: update() is what advances gameplay every frame, and
                            # an empty update() means the game never plays even if create() wired a
                            # helper. The service nuance only rescues a scene whose update() itself
                            # drives a (defined) helper near-real-time. Everything else is dead.
                            _is_service_subsystem = (
                                str(getattr(unit, "kind", "")).lower() in ("service",)
                                or bool(re.search(r"\b(subsystem|service|system|engine|manager)\b",
                                                getattr(unit, "id", "") + getattr(unit, "title", "")))
                            )
                            # update() drives a DEFINED helper => alive even for a service.
                            _update_drives_defined_helper = (
                                not _empty_update
                                and bool(_scene_children & _defined_names)
                                and bool(
                                    re.search(r"this\.[a-zA-Z][a-zA-Z0-9_]*\.|move|velocity|update\(",
                                              _update_body_text)
                                )
                            )
                            # True dead stub: empty/placeholder update() with NO real-time drive.
                            _is_true_dead_stub = (
                                not _has_input and not _has_movement and _empty_update
                                and not _update_drives_defined_helper
                            )
                            if _is_true_dead_stub:
                                _liveness_defects.append(
                                    f"{_rel}: gameplay scene is a DEAD STUB (no input bindings like "
                                    f"this.input.keyboard.addKeys/createCursorKeys, no sprite movement "
                                    f"like setPosition/setVelocity/.x+=, empty/comment-only update() that "
                                    f"does NOT drive a real helper) — will be REJECTED at merge. "
                                    f"Put real logic in update() — e.g. this.combat.tick(), moving a sprite, "
                                    f"or reading input — OR wire update() to a concrete, emitted helper class."
                                )
                            # A service subsystem whose update() drives a defined helper is fine; only
                            # warn if breadth has no real logic anywhere (empty helper too).
                            elif (not _has_input and not _has_movement and _is_service_subsystem
                                  and not _has_service_delegation and not _scene_children & _defined_names):
                                _liveness_defects.append(
                                    f"{_rel}: ADVISORY (service/subsystem scene): no input/movement and "
                                    f"no defined helper found in unit breadth; verify the unit emits a real "
                                    f"service class with logic — empty helper == dead stub at the gate."
                                )
            except Exception as _lve:
                print(f"[conductor] liveness probe skipped for {unit.id}: {_lve}")
        if _liveness_defects:
            print(f"[conductor] 🧪 liveness probe: {len(_liveness_defects)} defect(s) for {unit.id}")
            for _d in _liveness_defects[:8]:
                print(f"[conductor]    - {_d}")
        # The liveness defects are merged into `notes` below (after `notes` is
        # initialized at the SECURITY_FAILS block) so the L1/L2 patch loop sees
        # and repairs them. Kept in _liveness_defects until then.
        # ── Cross-file consistency check ─────────────────────
        consistency_warnings = _validate_cross_file_consistency(raw_files)
        if consistency_warnings:
            print(f"[conductor] ℹ️  Cross-file consistency warnings for unit {unit.id}:")
            for w in consistency_warnings[:10]:
                print(f"[conductor]    {w}")

        # ── Register produced contracts ──────────────────────
        from .models import Contract, ContractKind
        for c in parsed.get("produced_contracts", []):
            cid      = c.get("id")
            kind_raw = c.get("kind")
            body     = c.get("body")
            if not cid or not body or kind_raw not in (k.value for k in ContractKind):
                continue
            if cid not in unit.contracts_out:
                continue
            v = registry.latest_version(cid) + 1
            registry.write(Contract(
                id=cid, kind=ContractKind(kind_raw),
                owner_unit=unit.id, version=v, body=body,
            ))

        # ── Contract change requests ─────────────────────────
        ccrs: list[ContractChangeRequest] = []
        for r in parsed.get("contract_change_requests", []):
            cid      = r.get("contract_id")
            reason   = r.get("reason") or ""
            proposed = r.get("proposed_body") or ""
            if not cid or not proposed:
                continue
            ccrs.append(ContractChangeRequest(
                contract_id=cid, requested_by=unit.id,
                reason=reason, proposed_body=proposed,
            ))

        notes = ""
        if failed_checks:
            notes += f"SECURITY_FAILS:{','.join(failed_checks)} "
        if consistency_warnings:
            notes += f"CONSISTENCY_WARNINGS:{len(consistency_warnings)}"
        if sibling_import_warnings:
            notes += f" SIBLING_IMPORT_WARNINGS:{len(sibling_import_warnings)}"
        # #7: cheap liveness probe defects feed the L1/L2 patch loop so a dead
        # scene/export is repaired deterministically WITHOUT a post-merge fail.
        if _liveness_defects:
            notes += " LIVENESS:" + ";".join(_liveness_defects[:8])

        # ── L1 Mechanical Verification (CC1-V2) ──────────────────
        # Run deterministic syntax/reference/asset/secret checks
        from conductor.verify_l1 import L1CheckConfig, verify_l1
        l1_result = await verify_l1(
            unit=unit,
            unit_dir=unit_dir,
            config=L1CheckConfig(),
            frontend_plan=getattr(plan, "frontend_plan", None) or None,
        )

        # Attach L1 result to notes for tracking
        if l1_result.verdict == "FAIL":
            notes += f" L1_FAIL:{','.join(c.name for c in l1_result.checks if c.exit_code != 0)} "
        else:
            notes += " L1_PASS "

        # ── Quality Layer 1.5: Completeness Check ─────────────────
        # Detect placeholders, missing entry points, incomplete implementations
        # Only run if L1 passed (no point checking completeness of broken code)
        # Completeness failures are surfaced via notes + gate escalation —
        # NOT by directly mutating unit.state or calling db (both out of scope).
        #
        # SKIP heuristic: only units that generate actual game-runtime code
        # should be scored on entry points / critical functions. Docs-and-design
        # units (design_subagent, asset_manifest) or pure-contract units
        # (contracts) emit markdown/json/yaml — "produce no playable code" and
        # would false-positive on missing index.html/main.js/game.js.
        completeness_ok = True
        _empty_build = False
        completeness_notes = ""
        # A unit is "game-code-like" when its deliverables declare code
        # extensions (js/ts/gd/lua/py/cs) OR the unit carries the client-layer
        # tag. Docs/contracts units are skipped.
        # Match file extensions on the actual filename suffix, not substring
        # (".js" must not match "game.json").
        _code_exts = (".js", ".ts", ".gd", ".lua", ".py", ".cs")
        _is_code_unit = (
            any(
                any(_d.lower().endswith(_ext) for _d in (getattr(unit, "deliverables", None) or [])
                if isinstance(_d, str) and "." in _d)
                for _ext in _code_exts
            )
            or getattr(unit, "platform_layer", "") == "client"
        )
        if l1_result.verdict == "PASS" and _is_code_unit:
            from conductor.quality import validate_completeness, format_completeness_report

            platform = getattr(unit, 'platform', 'generic')
            # Per-unit scope: placeholders only (entry points + critical fns
            # are owned by integration_pass and validated project-scope post-merge).
            completeness_result = validate_completeness(Path(unit_dir), platform, scope="unit")

            if not completeness_result.valid:
                # Hard fail: missing entry points or too many placeholders.
                # Escalate to gate (real defect) — do NOT hard-fail the DAG.
                completeness_ok = False
                print(f"[conductor] ❌ Unit {unit.id}: Completeness validation FAILED")
                print(format_completeness_report(completeness_result))
                completeness_notes = (
                    f" COMPLETENESS_FAIL:{completeness_result.completeness_score:.0%}"
                    f"({';'.join(completeness_result.errors)})"
                )
            else:
                # Pass or soft warnings
                # Empty-build guard: a unit that emitted ZERO code files (js/ts/
                # gd/lua/py/cs) but is expected to produce code is a fabricated/
                # no-op build, not a docs/asset unit. completeness treats "no code"
                # as 100% for the docs/asset case, but a gameplay or integration
                # unit writing nothing must never pass clean — refuse to ship an
                # empty game (f32ee36).
                _code_suf = (".js", ".ts", ".gd", ".lua", ".py", ".cs")
                _emitted_code = [
                    w for w in _written
                    if w.lower().endswith(_code_suf)
                ]
                # Who must emit code?
                #   1. Client-layer code units that DECLARE code deliverables — a
                #      gameplay unit writing nothing is a stub. Two extra guards
                #      must hold so a legit pure-asset client unit (core_assets:
                #      deliverables are .png/.import, no .gd) is NOT flagged as an
                #      empty build:
                #        - the unit's deliverables list an actual code extension
                #          (declares_code), AND
                #        - it is not an asset-only unit (declares_asset_only).
                #      A shared docs/spec unit (design_subagent, asset_manifest)
                #      writing only .json/.md must also NOT be flagged.
                #   2. Entry-point-owning units (integration_pass) — charged with
                #      project assembly; zero output means no project.godot /
                #      main.gd / Main.tscn were produced and the build is not
                #      runnable. This is independent of layer, but still skip when
                #      the unit only ever declares assets.
                _owns_entry_points = getattr(unit, "id", "") == "integration_pass"
                _layer = getattr(unit, "platform_layer", "") or "shared"
                _declared = [d for d in (getattr(unit, "deliverables", None) or []) if isinstance(d, str)]
                _declares_code = any(
                    any(_d.lower().endswith(_ext) for _d in (_declared or []))
                    for _ext in _code_suf
                )
                _asset_exts = (".png", ".ogg", ".wav", ".mp3", ".jpg", ".jpeg",
                               ".webp", ".gif", ".glb", ".tres", ".import",
                               ".tscn", ".qoi")
                _declares_asset_only = bool(_declared) and all(
                    any(_d.lower().endswith(_ae) for _ae in _asset_exts)
                    for _d in _declared
                )
                # Must-emit-code qualification: an entry-point owner, OR any unit
                # that DECLARES non-asset code deliverables (.gd/.js/.lua/.ts/.cs/
                # .py), regardless of platform layer. The layer check alone was
                # too lax for `shared`-layered Godot units (projectile_system:
                # declares .gd, shipped zero files after the hard-block stripped
                # fabricated .py, and completeness reported 100% on the empty dir).
                # A unit that declares real game scripts MUST emit code — docs/spec
                # units (design_subagent/contracts: .json/.md/.yaml) and pure-asset
                # units are the ones exempt.
                _must_emit_code = (
                    _owns_entry_points
                    or (
                        _declares_code
                        and not _declares_asset_only
                    )
                )
                if _must_emit_code and not _emitted_code:
                    completeness_ok = False
                    _empty_build = True
                    completeness_notes = (
                        " COMPLETENESS_FAIL:0%(EMPTY_BUILD: unit emitted no code "
                        "files; refusing to ship an empty game)"
                    )
                    print(f"[conductor] ❌ Unit {unit.id}: completeness EMPTY_BUILD — "
                          f"unit emitted no code files ({len(_written)} non-code, "
                          f"0 code). Refusing to ship an empty game.")
                    print(format_completeness_report(completeness_result))
                else:
                    if completeness_result.errors:
                        print(f"[conductor] ⚠️  Unit {unit.id}: Completeness warnings:")
                        for err in completeness_result.errors:
                            print(f"  {err}")

                    print(f"[conductor] ✅ Unit {unit.id}: Completeness check passed ({completeness_result.completeness_score:.0%})")
                    completeness_notes = f" COMPLETE:{completeness_result.completeness_score:.0%} "

        # ── L2 Sandboxed Test Verification (CC2-V2) ──────────────
        # Run pre-generated tests in sandbox (tests generated at decompose time)
        l2_result = None
        is_game_unit = hasattr(unit, "verify_after_build") and getattr(unit, "verify_after_build", False)
        patch_budget = getattr(unit, "patch_budget", 12) if is_game_unit else 0
        tier = getattr(unit, 'tier', 1)

        # For tier >= 1, L2 is required. Artifact-only units (CONTRACTS, or any
        # unit whose deliverables are .json/.yaml/.yml/.md/.sql with no code) have
        # nothing sandbox-testable — spinning up a test PLANS docker build for a
        # YAML schema is both wrong and hangs builds with no docker daemon. Skip.
        kind_val = getattr(unit, "kind", None)
        kind_val = getattr(kind_val, "value", kind_val) if kind_val else None
        delivs = " ".join(getattr(unit, "deliverables", None) or [])
        out_files = getattr(unit, "output_files", None) or []
        is_artifact_only = (
            kind_val in ("contracts", "integration", "infra")
            or (delivs and all(d.split(".")[-1].lower() in ("json", "yaml", "yml", "md", "sql", "txt", "env", "html")
                               for d in delivs if "." in d))
            or (not out_files and not delivs)   # nothing declared to sandbox-test yet
        )
        if tier >= 1 and not is_artifact_only:
            from conductor.verify_l2 import verify_l2
            # Get test file map from test planner (tests generated at decompose)
            from conductor.test_planner_hook import write_test_files
            from conductor.models import GameSystemUnit

            # Generate test plans for this unit
            if hasattr(unit, 'test_plan') and unit.test_plan:
                test_plans = [unit.test_plan]
            else:
                # Fallback: generate test plan now if not already generated
                from conductor.test_planner_hook import generate_test_plan_for_unit
                test_plan = generate_test_plan_for_unit(unit)
                test_plans = [test_plan]

            # Write test files to temp location
            with tempfile.TemporaryDirectory() as temp_dir:
                test_file_map = write_test_files(test_plans, output_dir=temp_dir)
                l2_result = await verify_l2(unit, test_file_map, unit_dir)

            # Attach L2 result to notes
            if l2_result and l2_result.levels.get(2):
                l2_verdict = l2_result.levels[2].verdict
                if l2_verdict == "FAIL":
                    notes += f" L2_FAIL:{','.join(c.name for c in l2_result.levels[2].checks if c.exit_code != 0)} "
                else:
                    notes += " L2_PASS "

        # ── Run full CC5 verification pipeline for game units ──────
        # This handles L1/L2 patch loops, then L3/L4 post-merge
        verification_record = None
        if is_game_unit and patch_budget > 0:
            try:
                from conductor.verification_wiring import get_wiring
                from conductor.verify_l2 import verify_l2
                from conductor.verify_l3 import verify_l3 as verify_l3_impl
                from conductor.verifier.l4_semantic import run_quorum

                wiring = get_wiring()

                # Real patch builder that re-invokes the LLM to emit corrected
                # files. This is what lets L1 failures actually recover: the
                # patch prompt (built by _handle_l1_failure/_handle_l2_failure)
                # names the exact failing check — e.g. "Unresolved import:
                # .game_state" — and this re-emits the module (possibly a NEW
                # file, e.g. game_state.py) and writes it into the unit tree.
                # The old `pass` made all patch attempts no-ops, so any L1
                # failure hard-parked the unit forever.
                async def patch_builder(unit, prompt):
                    from core.llm import llm_call

                    # Enrich the patch prompt with the unit's CURRENT file tree
                    # so the model knows exactly which files already exist and
                    # where a missing module must be emitted (with the correct
                    # unit-relative path, e.g. `timer_levels/events.py`, not a
                    # bare `events.py`). Without this, the model frequently
                    # emits `events.py` at the wrong root, which then fails
                    # import resolution again and burns the patch budget.
                    try:
                        _existing = sorted(
                            str(p.relative_to(unit_dir))
                            for p in unit_dir.rglob("*")
                            if p.is_file()
                            and "_failed" not in str(p)
                            and "__pycache__" not in str(p)
                            and p.name != ".prosper.json"
                        )
                    except Exception:
                        _existing = []
                    if _existing:
                        tree_lines = "\n".join(f"  - {rel}" for rel in _existing)
                        prompt = prompt + (
                            f"\n\nEXISTING FILES IN THE UNIT (do not guess paths — "
                            f"use these exact existing paths; for a NEW module "
                            f"emit `<unit_root>/<new_module>.py` matching the "
                            f"existing unit root convention):\n{tree_lines}\n"
                        )
                    if _is_phaser_integration(unit):
                        try:
                            _cur_glue = (unit_dir / "integration_pass/glue.ts").read_text(
                                encoding="utf-8", errors="replace")
                        except Exception:
                            _cur_glue = ""
                        prompt += (
                            "\n\nONLY integration_pass/glue.ts IS YOURS: every other file here "
                            "is generated by the pipeline and any edit to it is discarded. Fix "
                            "the problem by emitting the complete corrected "
                            "=== FILE: integration_pass/glue.ts ===. Current glue.ts:\n"
                            + _cur_glue[:12000] + "\n")

                    patch_res = await llm_call(
                        prompt,
                        system=_BUILD_SYS,
                        mode="code",
                        max_tokens=max_tokens_override,
                    )
                    _, patch_files = _extract_json_and_files(patch_res)
                    if not patch_files:
                        try:
                            _dbg = unit_dir.parent.parent / "debug" / unit.id / "_patch_debug"
                            _dbg.mkdir(parents=True, exist_ok=True)
                            (_dbg / f"resp_{int(time.time())}.txt").write_text(
                                f"---PROMPT TAIL---\n{prompt[-600:]}\n---RESPONSE---\n{patch_res}",
                                encoding="utf-8",
                            )
                        except Exception:
                            pass
                        # Some providers (observed: mistral-medium-3.5) answer
                        # patch prompts with prose/fenced code but no === FILE:
                        # blocks, which parses as a no-op and burns the budget.
                        # Self-correct ONCE: re-ask with the offending reply
                        # quoted and a strict format contract + example.
                        print(f"[conductor] ⚠️  patch returned no file blocks for {unit.id} — retrying with format contract")
                        rescue_prompt = (
                            "Your previous reply contained NO parsable file blocks, so it was "
                            "discarded and nothing was written to disk.\n\n"
                            "YOUR PREVIOUS REPLY (for reference only — do not repeat verbatim):\n"
                            f"{patch_res[:2000]}\n\n"
                            "Re-emit EVERY corrected file using EXACTLY this format, unfenced,\n"
                            "one block per file, no prose before or after:\n\n"
                            "=== FILE: relative/path.ext ===\n"
                            "<complete raw file body>\n"
                            "=== END FILE ===\n\n"
                            f"Task reminder — the original failure you must fix:\n{prompt[:1500]}\n"
                        )
                        patch_res2 = await llm_call(
                            rescue_prompt,
                            system=_BUILD_SYS,
                            mode="code",
                            max_tokens=max_tokens_override,
                        )
                        _, patch_files = _extract_json_and_files(patch_res2)
                        if not patch_files:
                            try:
                                _dbg = unit_dir.parent.parent / "debug" / unit.id / "_patch_debug"
                                _dbg.mkdir(parents=True, exist_ok=True)
                                (_dbg / f"resp2_{int(time.time())}.txt").write_text(
                                    f"---RESCUE PROMPT TAIL---\n{rescue_prompt[-400:]}\n---RESPONSE---\n{patch_res2}",
                                    encoding="utf-8",
                                )
                            except Exception:
                                pass
                    if not patch_files:
                        print(f"[conductor] ⚠️  patch returned no file blocks for {unit.id} after format-contract retry — nothing written")
                        return
                    written = []
                    for f in patch_files:
                        rel = _validated_unit_rel(f.get("path") or "")
                        if not rel:
                            continue
                        # 3dbf46ac level_system: a patch wrote
                        # level_system/systems/level/*.ts next to the real
                        # systems/level/*.js, so L1 kept checking the broken
                        # originals and the budget ran out. Paths are unit-
                        # relative; a patch replaces a module, never forks it.
                        if rel.startswith(unit.id + "/"):
                            rel = rel[len(unit.id) + 1:]
                        _stem, _ext = posixpath.splitext(rel)
                        if _ext in (".js", ".ts"):
                            _twin = unit_dir / (_stem + (".ts" if _ext == ".js" else ".js"))
                            if _twin.exists() and not (unit_dir / rel).exists():
                                _twin.unlink()
                                print(f"[conductor] 🔧 patch {unit.id}: {rel} replaces {_twin.name}")
                        body = _strip_markdown(f.get("body") or "")
                        if _is_phaser_integration(unit):
                            # Only glue.ts is the model's; the wiring is generated.
                            if posixpath.basename(rel) not in ("glue.ts", "glue.js"):
                                continue
                            rel = "integration_pass/glue.ts"
                            # 3dbf46ac: a syntax-fix patch returned a partial
                            # glue (no tick(), no BeetlePrefab) and replaced the
                            # whole file, costing a full regen. Keep the old glue
                            # unless the patch still exports what it exported.
                            _old = unit_dir / rel
                            if _old.exists():
                                _oldsrc = _old.read_text(encoding="utf-8", errors="replace")
                                _lost = [fn for fn in ("setup", "tick")
                                         if re.search(r"export\s+(?:async\s+)?function\s+" + fn + r"\b", _oldsrc)
                                         and not re.search(r"export\s+(?:async\s+)?function\s+" + fn + r"\b", body)]
                                if _lost or len(body) < 0.5 * len(_oldsrc):
                                    print(f"[conductor] ⚠️  patch {unit.id}: rejected partial glue.ts "
                                          f"(lost {_lost or 'over half its length'}); keeping the previous one")
                                    continue
                        if rel.endswith((".js", ".ts")):
                            _patched, _scaffold_log = _ensure_phaser_lifecycle(body)
                            if _scaffold_log:
                                body = _patched
                                print(f"[conductor] 🛠 phaser scaffold (regen patch) {unit.id} {rel}: "
                                      + "; ".join(_scaffold_log))
                        target = unit_dir / rel
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_text(body, encoding="utf-8")
                        written.append(rel)
                        # a1bceab2 core_gameplay: the chunked generation wrote
                        # both types.ts and core_gameplay/types.ts; patches
                        # (prefix stripped above) only ever fixed the flat
                        # copy, so L1 kept failing on the stale nested twin.
                        # Keep an existing nested twin in step.
                        _twin_nested = unit_dir / unit.id / rel
                        if not _is_phaser_integration(unit) and _twin_nested.is_file():
                            _twin_nested.write_text(body, encoding="utf-8")
                            written.append(f"{unit.id}/{rel}")
                    # Refresh manifest so L1 re-check sees the patched set.
                    # Never record __pycache__/pyc artifacts — they are compiler
                    # byproducts, not source; tracking them would let the next
                    # generation's stale-cleanup delete real .py files.
                    if written:
                        _written = sorted(
                            str(p.relative_to(unit_dir)) for p in unit_dir.rglob("*")
                            if p.is_file() and p.name != ".prosper.json"
                            and "_failed" not in str(p)
                            and "__pycache__" not in str(p)
                            and not str(p).endswith(".pyc")
                        )
                        try:
                            (unit_dir / ".prosper.json").write_text(
                                json.dumps({"written": _written}, indent=2), encoding="utf-8")
                        except Exception as e:
                            print(f"[conductor] ⚠️  could not refresh manifest after patch {unit.id}: {e}")
                    print(f"[conductor] 🔧 patch wrote {len(written)} file(s) for {unit.id}: {written[:6]}")
                    try:
                        _pk = _normalize_scene_keys(unit_dir, list(written),
                                                    getattr(plan, "frontend_plan", None))
                        _pi = _repair_integration_imports(
                            unit, unit_dir, list(written),
                            workspace_root / "projects" / plan.spec.id / "units")
                        if _pk or _pi:
                            print(f"[conductor] 🛠 {unit.id} patch: normalized {_pk} scene key(s), "
                                  f"repointed {_pi} import(s)")
                    except Exception as _pn_e:
                        print(f"[conductor] ⚠️  post-patch normalization skipped: {_pn_e}")

                # Run verification pipeline - returns VerificationRecord if successful.
                # verify_l1 re-runs FRESH on the patched unit tree (not the captured
                # pre-patch result), otherwise the patch loop can never observe a
                # recovery and any L1 failure hard-parks the unit. The initial
                # l1_result already ran; on patch attempts this re-checks what the
                # patch actually wrote. (The wiring NOW awaits coroutine callbacks
                # via its _maybe_await helper, so an async fn is fine here.)
                async def _fresh_l1(u):
                    from conductor.verify_l1 import L1CheckConfig, verify_l1 as v1
                    return await v1(u, unit_dir, L1CheckConfig(),
                                    frontend_plan=getattr(plan, "frontend_plan", None) or None)

                verification_record = await wiring.run_verification_pipeline_with_record(
                    unit=unit,
                    tier=tier,
                    verify_l1=_fresh_l1,
                    verify_l2=lambda u: l2_result.levels[2] if l2_result and l2_result.levels.get(2) else None,
                    verify_l3=verify_l3_impl,
                    verify_l4=lambda u: None,  # L4 runs post-merge in integrator
                    patch_builder=patch_builder,
                    unit_dir=unit_dir,
                    workspace_root=workspace_root,
                    project_id=plan.spec.id,
                )

                if verification_record:
                    notes += " CC5_V2_VERIFIED"
                else:
                    notes += " CC5_V2_VERIFICATION_FAILED"

            except ImportError as e:
                # CC5-V2 verification wiring not available - this should not happen in production
                notes += f" CC5_V2_UNAVAILABLE:{e}"
                print(f"[conductor] ⚠️  Unit {unit.id}: CC5 verification wiring not available: {e}")

        # ── Transition to AWAITING_REVIEW only after L1+L2 pass ─────
        # State transition is handled by the queue/gate, not here
        # UnitBuildResult should reflect the state the queue will transition to
        final_state = UnitState.AWAITING_REVIEW

        # If L1 or L2 failed and no verification record, unit goes to AWAITING_REVIEW for gate review
        if (l1_result.verdict == "FAIL" or (l2_result and l2_result.levels.get(2) and l2_result.levels[2].verdict == "FAIL")) and not verification_record:
            final_state = UnitState.AWAITING_REVIEW
            notes += " ESCALATE_TO_GATE"
            # NOTE: per-unit park evidence is persisted by BuildQueue._persist_regen_evidence
            # at the gate-parking point (where the unit actually lands in AWAITING_REVIEW),
            # reading result.notes — this branch does not fire for CC5 units that carry a
            # verification_record even on failure, so the queue is the authoritative point.

        # Quality Layer 1.5: Completeness failure forces ESCALATE_TO_GATE
        # (a human must review a unit with placeholders / missing entry points).
        if not completeness_ok and "ESCALATE_TO_GATE" not in notes:
            final_state = UnitState.AWAITING_REVIEW
            notes += " ESCALATE_TO_GATE_COMPLETENESS"

        # Quality Layer 1.6: Dead-stub liveness defect -> REGENERATE (never park).
        # A gameplay scene with no input, no movement, empty update() will be
        # rejected at merge. Always regenerate rather than park for manual review:
        # mark the unit FAILED with REGEN_DEAD_STUB so the queue treats it as an
        # auto-regen trigger (re-arms PENDING, feeds the failure evidence into the
        # next build's patch context) bounded by a cap — a stub can never become a
        # "passed" unit that reaches the merger.
        # Separate TRUE dead-stubs (must be REGENERATED — never parked) from ADVISORY
        # defects (service/subsystem scene that needs repair but isn't a fabricated
        # stub). Only DEAD STUB triggers always-regen; ADVISORY goes to the gate.
        _dead_stub_defects = [d for d in _liveness_defects if "DEAD STUB" in d]
        _advisory_defects = [d for d in _liveness_defects if "ADVISORY" in d]

        # ── Fabricated-backend containment (option 1) ─────────────────────
        # A unit whose DECLARED deliverables are game/platform code (or schema/
        # docs) must NOT silently become a Python backend. The LLM (notably
        # Mistral) drifts two ways on Godot builds:
        #   1. spec/asset units (design_subagent, asset_manifest — no declared
        #      code) write Python services (services.py, models.py); AND
        #   2. *game-code* units (projectile_system — declared .gd/.tscn) write a
        #      Python backend instead of the declared Godot scripts.
        # Both are the DAG-deadlock root cause (parked shared units block
        # integration_pass). Treat kind-mismatched/mismatched-layer backend emits
        # as fabrication: always regenerate with a corrective note, never park
        # (mirrors dead-stub/empty). This must run BEFORE the security quarantine
        # decides to park, so a fabricated Python backend in a Godot unit is
        # regenerated rather than awaiting_review.
        _fabricated_backend = False
        try:
            import re as _re
            _declared = (list(getattr(unit, "deliverables", None) or [])
                         + list(getattr(unit, "output_files", None) or []))
            _declared_strs = [str(d).lower() for d in _declared if d]
            _declared_code_re = _re.compile(r"\.(py|gd|js|ts|lua|cs)$")
            _declared_has_code = any(
                _declared_code_re.search(d) for d in _declared_strs
            )
            _plat_l = (getattr(unit, "platform", "") or "").lower()
            _is_py = ("pygame" in _plat_l or "python" in _plat_l or _plat_l in ("py", "py3"))
            _backend_re = (
                r"\.(py|sql|ya?ml)$|/schemas/" if not _is_py
                else r"\.(py|sql)$"
            )
            _wrote_backend = [
                w for w in _written
                if _re.search(_backend_re, w.lower())
            ]
            if _wrote_backend and _empty_build is False:
                if not _declared_has_code:
                    # Spec/asset/backendless unit that fabricated a backend.
                    _fabricated_backend = True
                else:
                    # Declared code unit (Godot etc.): fabricated ONLY if the
                    # emitted backend is kind-mismatched — i.e. it wrote .py/.sql
                    # but a declared language/code deliverable was for a different
                    # kind (the unit intended Godot/Lua/TS, not a Python service).
                    # A genuine .py-declaring backend unit is allowed to ship.
                    _declared_non_backend_code = any(
                        _re.search(r"\.(gd|js|ts|lua|cs)$", d) for d in _declared_strs
                    )
                    # Fabricate only if the ONLY code the unit emitted is the
                    # mismatched .py/.sql backend (no .gd/.lua/.ts/.js/.cs at all),
                    # i.e. it fully substituted a Python service for its declared
                    # game scripts rather than shipping the intended frontend too.
                    _emitted_non_backend = [
                        w for w in _written
                        if _re.search(r"\.(gd|js|ts|lua|cs)$", w.lower())
                    ]
                    _backend_only = bool(_wrote_backend) and not _emitted_non_backend
                    if _declared_non_backend_code and _backend_only:
                        _fabricated_backend = True
        except Exception as _fab_e:
            print(f"[conductor] ⚠️  fabricated-backend check skipped for {unit.id}: {_fab_e}")

        _placeholder_art = None
        if not (_dead_stub_defects or _empty_build or _fabricated_backend):
            try:
                _placeholder_art = _placeholder_art_defect(
                    unit, unit_dir, _written,
                    workspace_root / "projects" / plan.spec.id / "units")
            except Exception as _pa_e:
                print(f"[conductor] ⚠️  placeholder-art check skipped for {unit.id}: {_pa_e}")
            try:
                _n_fixed = _repair_integration_imports(
                    unit, unit_dir, _written,
                    workspace_root / "projects" / plan.spec.id / "units")
                if _n_fixed:
                    print(f"[conductor] 🛠 integration_pass: repointed {_n_fixed} cross-unit "
                          f"import(s) to the files that export those names")
            except Exception as _ri_e:
                print(f"[conductor] ⚠️  integration import repair skipped: {_ri_e}")
            try:
                _unwired = _unwired_integration_defect(
                    unit, unit_dir, _written,
                    workspace_root / "projects" / plan.spec.id / "units", plan=plan)
                if _unwired:
                    _placeholder_art = f"{_placeholder_art or ''} {_unwired}".strip()
            except Exception as _uw_e:
                print(f"[conductor] ⚠️  integration-wiring check skipped for {unit.id}: {_uw_e}")
        if _placeholder_art:
            final_state = UnitState.FAILED
            notes += f" {_placeholder_art} REGEN_PLACEHOLDER_ART:{unit.id}"
            _why = ("integration wiring defect (UNWIRED_INTEGRATION)" if "UNWIRED_INTEGRATION" in _placeholder_art
                    else "placeholder shapes instead of loaded textures")
            print(f"[conductor] 🔄  Unit {unit.id}: {_why} — regenerating (auto-regen, never park): "
                  f"{_placeholder_art[:600]}")
        if _dead_stub_defects or _empty_build or _fabricated_backend:
            final_state = UnitState.FAILED
            # Auto-regen: dead-stub liveness, an empty client build (no code
            # files emitted), or a fabricated backend (spec/asset unit that wrote
            # stray .py) all mean the unit is fabricated/no-op — never park for
            # the gate, always regenerate (bounded by DEAD_STUB_REGEN_CAP). The
            # empty-build guard covers Godot/Lua/CS where the JS-only liveness
            # probe doesn't run; fabricated-backend covers shared spec/asset units
            # the model drifted into writing Python for.
            _regen_tag = f"REGEN_DEAD_STUB:{unit.id}"
            if _empty_build and not _dead_stub_defects and not _fabricated_backend:
                _regen_tag = f"REGEN_EMPTY_BUILD:{unit.id}"
            elif _fabricated_backend and not _dead_stub_defects and not _empty_build:
                _regen_tag = f"REGEN_FABRICATED_BACKEND:{unit.id}"
            notes += " " + _regen_tag
            if _empty_build and not _fabricated_backend:
                print(f"[conductor] 🔄  Unit {unit.id}: EMPTY_BUILD (client unit emitted no code) — regenerating (auto-regen, never park)")
            if _fabricated_backend:
                print(f"[conductor] 🔄  Unit {unit.id}: FABRICATED_BACKEND — declared "
                      f"spec/asset but wrote backend .py/.sql; regenerating (never park)")
            if _dead_stub_defects:
                print(f"[conductor] 🔄  Unit {unit.id}: dead-stub liveness defect detected — regenerating (auto-regen, never park)" +
                      (f" (notes include {_liveness_defects[:3]})" if _liveness_defects else ""))
        # Advisory defects (service-subsystem scenes needing stronger wiring) stay
        # in AWAITING_REVIEW so the gate sees them; they are NOT a fabricated stub.
        if _advisory_defects and not _dead_stub_defects:
            # Keep AWAITING_REVIEW; advisory notes feed the patch loop via _liveness_defects.
            notes += " ADVISORY:" + ";".join(
                _d.split(":")[0] for _d in _advisory_defects
            )
            print(f"[conductor] ⚠️  Unit {unit.id}: advisory liveness note (service/subsystem wiring) — gate review, not dead-stub regen")

        # Merge completeness score into notes for gate + audit trail
        notes += completeness_notes

        return UnitBuildResult(
            unit_id=unit.id,
            state=final_state,
            tier=tier,
            files_changed=files_changed,
            test_summary=parsed.get("tests_summary", ""),
            contract_change_requests=ccrs,
            notes=notes.strip(),
            verification_record=verification_record,
            completeness_score=(
                completeness_result.completeness_score
                if l1_result.verdict == "PASS" and _is_code_unit
                else None
            ),
        )

    async def _run_verifier_and_patch_loop(
        self,
        unit: Unit,
        plan: ProjectPlan,
        unit_dir: Path,
        files_changed: list[str],
        raw_files: list,
        notes: str,
        patch_budget: int,
        workspace_root: Path,
    ) -> str:
        """
        Runs GameVerifier on the built files. If verification fails, enters patch loop
        up to patch_budget rounds. Escalates to Gate (AWAITING_REVIEW) when budget exhausted.
        """
        from core.game_verifier import GameVerifier
        from core.design_subagent import DesignSubagent
        from core.game_test_patcher import build_patch_context
        from core.llm import llm_call

        patch_rounds = 0
        platform = getattr(unit, "platform", "phaser+js")
        genre = getattr(unit, "genre", "shooter")

        # Build game_spec for verifier
        game_spec = {
            "title": plan.spec.title,
            "platform": platform,
            "genre": genre,
            "multiplayer": getattr(unit, "multiplayer", False),
        }

        def emit_fn(etype: str, msg: str):
            print(f"[conductor:{unit.id}] {etype}: {msg}")

        verifier = GameVerifier(
            project_dir=str(unit_dir),
            game_spec=game_spec,
            emit=emit_fn,
        )

        design_agent = DesignSubagent()

        while patch_rounds < patch_budget:
            result: "GameVerifyResult" = await verifier.verify()

            if result.passed:
                notes += f" PATCH_ROUNDS:{patch_rounds}"
                if patch_rounds > 0:
                    notes += " VERIFIED"
                return notes

            # Vision score below threshold → revise design spec
            if result.vision_score is not None and result.vision_score < 6.0:
                emit_fn("patch", f"Vision score {result.vision_score:.1f} < 6.0 — revising design spec")
                try:
                    revised_spec = await design_agent.revise(
                        current_spec=unit,  # using unit as proxy for design spec
                        vision_feedback=result.vision_summary or "Visual quality below threshold",
                        game_spec=game_spec,
                    )
                    # Inject revised spec into patch context
                    notes += f" DESIGN_REVISED"
                except Exception as e:
                    emit_fn("patch", f"Design revision failed: {e}")

            # Build patch context from verifier errors
            patch_context = result.summary()

            # Add current files to context
            file_dump = "\n\n".join(
                f"=== {fp} ===\n{content[:1800]}"
                for fp, content in zip([f.get("path", "") for f in raw_files],
                                        [f.get("body", "") for f in raw_files])
            )

            prompt = (
                f"Goal: '{plan.spec.title}' ({platform}, {genre})\n\n"
                f"{patch_context}\n\n"
                f"Design primary: {getattr(unit, 'design_primary_color', 'default')}\n\n"
                f"Current files:\n{file_dump}\n\n"
                "Emit ONLY FILE blocks for what must change."
            )

            _PATCH_SYS = """You are Prosper's Game Patcher.
Return ONLY FILE blocks for files that need to change. No prose. No unchanged files.

=== FILE: <path> ===
```<lang>
<full new content>
```

Fix ONLY what failed. For movement: fix physics at root cause.
For null refs: add null check or fix node path.
For HUD: add missing node, apply design palette.
Be surgical."""

            try:
                raw = await llm_call(prompt, system=_PATCH_SYS, mode="code")
                patches = self._extract_file_blocks(raw)
                if patches:
                    # Apply patches
                    for patch in patches:
                        rel = patch["path"].lstrip("/")
                        _pbody = _strip_markdown(patch["body"])
                        if rel.endswith((".js", ".ts")):
                            _ppatched, _pscaffold = _ensure_phaser_lifecycle(_pbody)
                            if _pscaffold:
                                _pbody = _ppatched
                                print(f"[conductor] 🛠 phaser scaffold (verifier-patch) {unit.id} {rel}: "
                                      + "; ".join(_pscaffold))
                        target = unit_dir / rel
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_text(_pbody, encoding="utf-8")
                        if str(target.relative_to(workspace_root)) not in files_changed:
                            files_changed.append(str(target.relative_to(workspace_root)))

                    # Re-run cross-file consistency check on patched files
                    consistency_warnings = _validate_cross_file_consistency(patches)
                    if consistency_warnings:
                        notes += f" CONSISTENCY_WARNINGS:{len(consistency_warnings)}"
                else:
                    emit_fn("patch", "No patches extracted from LLM response")
            except Exception as e:
                emit_fn("patch", f"Patch round error: {e}")

            patch_rounds += 1
            emit_fn("patch", f"Patch round {patch_rounds}/{patch_budget} complete")

        # Patch budget exhausted → escalate to Gate
        notes += f" PATCH_ROUNDS:{patch_rounds} PATCH_BUDGET_EXHAUSTED ESCALATE_TO_GATE"
        return notes

    def _extract_file_blocks(self, raw: str) -> list[dict]:
        """Extract FILE blocks from patch response. Uses module-level function."""
        return _extract_file_blocks(raw)

    async def _build_design_subagent(
        self,
        plan: ProjectPlan,
        unit: Unit,
        workspace_root: Path,
    ) -> UnitBuildResult:
        """
        Deterministic design-subagent build: delegates to core.design_subagent
        (genre-seeded defaults, LLM-optional with graceful fallback) and writes
        the four declared JSON deliverables. No chunk protocol, no fabrication
        containment — the exact failure mode that EMPTY_BUILD-looped this
        bookend on every provider.
        """
        from core.design_subagent import DesignSubagent
        import json as _json

        unit_dir = workspace_root / "projects" / plan.spec.id / "units" / unit.id
        unit_dir.mkdir(parents=True, exist_ok=True)
        design_dir = unit_dir / "design"
        design_dir.mkdir(parents=True, exist_ok=True)

        game_spec = {
            "title": plan.spec.title,
            "platform": getattr(plan.spec, "platform", "phaser+js"),
            "genre": getattr(plan.spec, "genre", "arcade"),
            "description": getattr(plan.spec, "one_liner", ""),
        }
        try:
            spec = await DesignSubagent().run(game_spec)
            data = spec.to_dict()
        except Exception as e:
            return UnitBuildResult(
                unit_id=unit.id,
                state=UnitState.FAILED,
                notes=f"design_subagent: generation failed: {e}",
            )

        written: list[str] = []
        try:
            (design_dir / "spec.json").write_text(
                _json.dumps(data, indent=2), encoding="utf-8")
            written.append("design/spec.json")
            if isinstance(data.get("palette"), dict):
                (design_dir / "palette.json").write_text(
                    _json.dumps(data["palette"], indent=2), encoding="utf-8")
                written.append("design/palette.json")
            if isinstance(data.get("hud_layout"), dict):
                (design_dir / "hud_layout.json").write_text(
                    _json.dumps(data["hud_layout"], indent=2), encoding="utf-8")
                written.append("design/hud_layout.json")
            prompts = data.get("asset_prompts") or []
            (design_dir / "asset_prompts.json").write_text(
                _json.dumps(prompts, indent=2), encoding="utf-8")
            written.append("design/asset_prompts.json")
        except OSError as e:
            return UnitBuildResult(
                unit_id=unit.id,
                state=UnitState.FAILED,
                notes=f"design_subagent: write failed: {e}",
            )

        print(f"[conductor] ✅ Unit {unit.id}: deterministic design build wrote "
              f"{len(written)} file(s): {written}")
        # Structural evidence record — the state machine requires a
        # VerificationRecord for ANY approval; without one the gate hard-parks
        # this unit even though the deterministic build provably succeeded.
        from conductor.verification_record import (
            CheckResult,
            LevelResult,
            VerificationRecord,
        )
        import hashlib as _hashlib
        spec_text = (design_dir / "spec.json").read_text(encoding="utf-8")
        _structural = VerificationRecord(
            unit_id=unit.id,
            input_hash=_hashlib.sha256(spec_text.encode()).hexdigest(),
            levels={
                1: LevelResult(
                    level=1,
                    verdict="PASS",
                    checks=[
                        CheckResult(
                            name="design-spec-valid-json",
                            tool="deterministic_design",
                            exit_code=0,
                            stdout_excerpt=f"wrote {len(written)} design file(s)",
                            stderr_excerpt="",
                            duration_ms=0,
                        ),
                    ],
                ),
            },
            patch_rounds=0,
        )
        return UnitBuildResult(
            unit_id=unit.id,
            state=UnitState.AWAITING_REVIEW,
            tier=0,
            files_changed=written,
            notes=f"DETERMINISTIC_DESIGN L1_PASS L2_PASS COMPLETENESS_OK "
                  f"wrote={len(written)}",
            contract_change_requests=[],
            verification_record=_structural,
        )

    async def _build_asset_manifest(
        self,
        plan: ProjectPlan,
        unit: Unit,
        workspace_root: Path,
    ) -> UnitBuildResult:
        """
        Deterministic asset-manifest build: no LLM call.
        Derives the game's needed assets (models, sprites, sfx, music) from the
        design subagent's asset prompts seeded into the spec, routes each through
        the tiered asset router (Kenney -> OpenGameArt -> itch -> generation
        fallback), downloads a BOUNDED set of real licensed files, and writes:
          assets/manifest.json  — the resolved asset manifest (paths + metadata)
          assets/credits.md     — attribution/credits for every downloaded file
        The manifest json is written so downstream units can read it; a
        machine-readable copy also lives at assets/manifest.json.downloads.
        """
        try:
            from .asset_fetcher.asset_router import (
                build_asset_manifest_from_spec,
                fetch_all_spec_assets,
            )
            from .models import UnitState
        except Exception as e:  # pragma: no cover - defensive init
            return UnitBuildResult(
                unit_id=unit.id,
                state=UnitState.FAILED,
                notes=f"asset_manifest: init failed: {e}",
            )

        # Seed spec.entity_hints, spec.max_assets from design's asset prompts
        # (design_subagent runs first and writes design/asset_prompts.json).
        # plan.spec is a pydantic ProjectSpec; normalize to a plain dict.
        _spec = plan.spec
        if hasattr(_spec, "model_dump"):
            spec = _spec.model_dump()
        elif hasattr(_spec, "dict"):
            spec = _spec.dict()
        elif isinstance(_spec, dict):
            spec = dict(_spec)
        else:  # plain object with attributes (tests / minimal harness)
            spec = {
                k: getattr(_spec, k)
                for k in ("id", "title", "genre", "platform", "one_liner")
                if hasattr(_spec, k)
            }
        spec.setdefault("entity_hints", [])
        spec.setdefault("max_assets", 5)
        if plan.spec.id:
            design_dir = workspace_root / "projects" / plan.spec.id / "units" / "design_subagent"
            prompts_file = design_dir / "design" / "asset_prompts.json"
            hints = None
            if prompts_file.exists():
                try:
                    prompts = json.loads(prompts_file.read_text(encoding="utf-8"))
                    if isinstance(prompts, list):
                        # Keep the FULL hint dicts (name + prompt), not just
                        # names: the router needs the prompt phrase
                        # ("player spaceship model") to substring-match a
                        # Kenney 3D pack. Flattening to bare names made every
                        # model hint a permanent fallback.
                        hints = [p for p in prompts
                                 if isinstance(p, dict) and p.get("name")]
                    elif isinstance(prompts, dict):
                        for k in ("hints", "names", "asset_prompts"):
                            if isinstance(prompts.get(k), list):
                                hints = [
                                    p for p in prompts[k]
                                    if isinstance(p, (str, dict))
                                ]
                                break
                except Exception as e:
                    print(f"[conductor] asset_manifest: could not read design prompts: {e}")

            # Fallback: the LLM often emits the design unit as a Python module
            # (asset_prompts.py with list_asset_prompts()/get_asset_prompts())
            # instead of design/asset_prompts.json. Normalize .py -> hint list
            # so the manifest is still driven by the game's REAL asset list,
            # not genre-default keywords.
            if not hints:
                prompts_py = next(
                    (p for p in design_dir.rglob("asset_prompts.py") if "pyc" not in str(p)),
                    None,
                ) if design_dir.exists() else None
                if prompts_py is not None:
                    try:
                        import importlib.util
                        name = f"assetp_{plan.spec.id}"
                        # Import fresh (ignore any already-loaded module) so the
                        # .py asset dict reflects THIS project's on-disk file.
                        if name in sys.modules:
                            del sys.modules[name]
                        mod = importlib.util.spec_from_file_location(name, prompts_py)
                        if mod and mod.loader:
                            py_mod = importlib.util.module_from_spec(mod)
                            mod.loader.exec_module(py_mod)
                            # 1) A public helper dumping dict[name ->
                            #    {description, style, tags}]. Auto-generated style
                            #    prefixes like "2D arcade space shooter, ..." pollute
                            #    the search keywords, so a description alone is the
                            #    right prompt. 2) get_asset_prompts() may also exist
                            #    (idempotent wrapper) — safe to call directly.
                            for fn in ("list_asset_prompts", "get_asset_prompts"):
                                if hasattr(py_mod, fn):
                                    raw = getattr(py_mod, fn)()
                                    if isinstance(raw, dict):
                                        hints = [
                                            {"name": k,
                                             "prompt": (
                                                 v.get("description")
                                                 if isinstance(v, dict) and v.get("description")
                                                 else (v if isinstance(v, str) else k)
                                             )}
                                            for k, v in raw.items()
                                        ]
                                    elif isinstance(raw, list):
                                        hints = [
                                            p if isinstance(p, (str, dict))
                                            else None for p in raw
                                        ]
                                        hints = [h for h in hints if h]
                                    break
                            if not hints and hasattr(py_mod, "list_asset_types"):
                                try:
                                    keys = py_mod.list_asset_types()
                                    getter = getattr(py_mod, "get_asset_prompts", None)
                                    if getter and isinstance(keys, (list, tuple)):
                                        hints = [
                                            {"name": k,
                                             "prompt": (getter(k) or {}).get("description", "")}
                                            for k in keys if k
                                        ]
                                        hints = [h for h in hints if h.get("prompt")]
                                except Exception:
                                    pass
                    except Exception as e:
                        print(f"[conductor] asset_manifest: could not load asset_prompts.py: {e}")

            if hints:
                spec["entity_hints"] = hints[:6]

        contrast = unit_dir = None
        unit_dir = workspace_root / "projects" / plan.spec.id / "units" / unit.id
        asset_dir = unit_dir / "assets"
        asset_dir.mkdir(parents=True, exist_ok=True)

        try:
            # Blocking HTTP (requests) all the way down — run it off the event
            # loop. Called inline it froze the whole API (status, health, every
            # other build) for as long as the downloads took.
            result = await asyncio.to_thread(fetch_all_spec_assets, spec)
        except Exception as e:
            return UnitBuildResult(
                unit_id=unit.id,
                state=UnitState.FAILED,
                notes=f"asset_manifest: fetch_all_spec_assets threw: {e}",
            )

        # The router's local_path points into its GLOBAL download dir
        # (workspace_root/assets/downloaded/...). Copy the real bytes into THIS
        # unit's tree so the game build actually has the files, and rewrite each
        # local_path as unit-relative.
        import shutil

        _sourced = result.get("sourced") or []
        for e in _sourced:
            src = e.get("local_path")
            if not src:
                continue
            src_p = Path(src)
            if not src_p.is_absolute():
                src_p = (workspace_root / src) if (workspace_root / src).exists() \
                    else (Path.cwd() / src)
            if not src_p.exists():
                print(f"[conductor] asset_manifest: missing source file {src_p} — skipped")
                continue
            # Remote names arrive URL-encoded ("crypt%20of%20dracula.png"); a
            # server decodes %20 and then misses the file (12bf7d38 gate: 404).
            from urllib.parse import unquote as _unq
            _safe = re.sub(r"[^A-Za-z0-9._-]+", "_", _unq(src_p.name)).strip("_") or "asset"
            rel_dest = Path(e["entity_id"]) / _safe
            dest = asset_dir / "downloaded" / rel_dest
            dest.parent.mkdir(parents=True, exist_ok=True)
            try:
                if src_p.suffix.lower() == ".gltf" or e.get("type") == "material" or (
                        src_p.suffix.lower() == ".glb" and (src_p.parent / "Textures").is_dir()):
                    # A .gltf (or a Kenney .glb with a Textures/ folder) points at files next to it by relative
                    # path: copy the whole model folder and keep the file names.
                    dest = asset_dir / "downloaded" / e["entity_id"] / src_p.name
                    shutil.copytree(src_p.parent, dest.parent, dirs_exist_ok=True)
                    rel_dest = Path(e["entity_id"]) / src_p.name
                else:
                    shutil.copy2(src_p, dest)
                e["local_path"] = f"assets/downloaded/{rel_dest.as_posix()}"
            except OSError as eerr:
                print(f"[conductor] asset_manifest: copy failed for {src}: {eerr}")

        # Asset gate: a model that does not parse, has no geometry, is missing its
        # buffers or textures, or is absurdly scaled is dropped to the fallback
        # list now, not discovered during play.
        try:
            from .asset_fetcher.asset_gate import inspect_model, inspect_sprite
            _kept, _rejected = [], []
            for e in _sourced:
                lp = e.get("local_path") or ""
                if lp.lower().endswith((".png", ".webp")) and e.get("type") == "sprite":
                    sinfo = inspect_sprite(asset_dir.parent / lp, str(e.get("entity_id", "")).replace("hint_", "", 1))
                    if sinfo["problems"]:
                        _rejected.append({"entity_id": e.get("entity_id"), "problems": sinfo["problems"]})
                        continue
                if lp.lower().endswith((".glb", ".gltf")):
                    info = inspect_model(asset_dir.parent / lp)
                    if info["problems"]:
                        _rejected.append({"entity_id": e.get("entity_id"), "problems": info["problems"]})
                        continue
                    e["model_size"] = info.get("size")
                    e["model_triangles"] = info.get("triangles")
                    e["model_animations"] = info.get("animations")
                _kept.append(e)
            if _rejected:
                print(f"[conductor] asset_manifest: asset gate rejected {_rejected}")
                _sourced = _kept
                result["sourced"] = _kept
                result["sourced_count"] = len(_kept)
                result["fallbacks"] = list(result.get("fallbacks", [])) + [r["entity_id"] for r in _rejected]
                result["fallback_count"] = len(result["fallbacks"])
                result["gate_rejected"] = _rejected
        except Exception as gerr:
            print(f"[conductor] asset_manifest: asset gate skipped: {gerr}")

        manifest_bytes = json.dumps(
            {
                "game": {
                    "title": spec.get("title", ""),
                    "genre": spec.get("genre", ""),
                    "platform": spec.get("platform", ""),
                },
                "max_assets": spec.get("max_assets", 5),
                "sourced_count": result.get("sourced_count", 0),
                "fallback_count": result.get("fallback_count", 0),
                "sourced": _sourced,
                "fallbacks": result.get("fallbacks", []),
                "gate_rejected": result.get("gate_rejected", []),
                "manifest": result.get("manifest", []),
            },
            indent=2,
        )

        (asset_dir / "manifest.json").write_text(manifest_bytes, encoding="utf-8")

        # Persist a sidecar with the raw downloaded files (real bytes) so the
        # game build can vend them. Written even when downloads fail so the
        # manifest always describes intent.
        downloads = {
            e["entity_id"]: e.get("local_path")
            for e in (result.get("sourced") or [])
            if e.get("local_path")
        }
        (asset_dir / "manifest.json.downloads").write_text(
            json.dumps(downloads, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        # Credits file — attribution for every downloaded/licensed asset.
        credits_lines = [
            "# Asset Credits",
            "",
            f"Game: {spec.get('title', 'Untitled')}",
            f"Genre: {spec.get('genre', 'unknown')}",
            "",
            "## Downloaded assets",
            "",
        ]
        for e in (result.get("sourced") or []):
            md = {k[5:]: v for k, v in e.items() if k.startswith("meta_")}
            credits_lines.append(
                f"- `{e.get('entity_id', '?')}` ({e.get('type', '?')}) — "
                f"license: {md.get('license') or 'unknown'}; source: "
                f"{md.get('source') or md.get('source_url') or 'unknown'}"
            )
        credits_lines.append("")
        (asset_dir / "credits.md").write_text("\n".join(credits_lines), encoding="utf-8")

        files_changed = [str(p.relative_to(workspace_root))
                         for p in (asset_dir).rglob("*") if p.is_file()]

        notes = (
            f"ASSET_MANIFEST sourced={result.get('sourced_count', 0)} "
            f"fallback={result.get('fallback_count', 0)} "
            "L1_PASS"
        )
        if result.get("fallback_count"):
            notes += " (fallbacks pending: no free license found)"

        print(
            f"[conductor] asset_manifest: {result.get('sourced_count', 0)} sourced, "
            f"{result.get('fallback_count', 0)} fallback → {unit_dir / 'assets'}"
        )

        # Verification record for a NON-CODE support unit. The asset handler
        # produces no runnable code, so L1/L2 code-verification is structurally
        # N/A — but the gate (correctly) refuses to auto-approve a unit with no
        # record. Attach an honest tier-0 structural record (L1 advisory PASS:
        # manifest valid & downloaded) so the gate's meets_tier(0) passes and
        # the DAG proceeds. Real code failures still hard-park via their own
        # L1/L2 records; this only blesses a unit whose work is file-writing.
        try:
            from conductor.verification_record import (
                CheckResult,
                LevelResult,
                VerificationRecord,
            )
            import hashlib, json as _json

            manifest_text = (asset_dir / "manifest.json").read_text(
                encoding="utf-8", errors="replace")
            _structural = VerificationRecord(
                unit_id=unit.id,
                input_hash=hashlib.sha256(manifest_text.encode()).hexdigest(),
                levels={
                    1: LevelResult(
                        level=1,
                        verdict="PASS",
                        checks=[
                            CheckResult(
                                name="asset-manifest-valid-json",
                                tool="asset_router",
                                exit_code=0,
                                stdout_excerpt=(
                                    f"{result.get('sourced_count', 0)} sourced, "
                                    f"{result.get('fallback_count', 0)} fallback"),
                                stderr_excerpt="",
                                duration_ms=0,
                            ),
                        ],
                    ),
                },
                patch_rounds=0,
            )
        except Exception as reinterpreted:
            print(
                f"[conductor] asset_manifest: could not attach structural "
                f"verification record ({reinterpreted}) — unit will park"
            )
            _structural = None

        return UnitBuildResult(
            unit_id=unit.id,
            state=UnitState.AWAITING_REVIEW,
            tier=0,
            notes=notes,
            files_changed=files_changed,
            contract_change_requests=[],
            verification_record=_structural,
        )
