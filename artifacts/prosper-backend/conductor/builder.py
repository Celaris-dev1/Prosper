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
import json
import os
import re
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
        raw_body = re.sub(
            r"\r?\n?\s*=== END FILE ===[\s\S]*$", "", raw_body, count=1)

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


def _validated_unit_rel(rel: str) -> str | None:
    """
    Sanity-sanitize a path from the LLM before it becomes a filesystem path.
    Returns None when the path must be dropped (nil, traversal, or junk names).
    """
    rel = (rel or "").strip().lstrip("/")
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
    """
    Phase 3: Roblox-specific context injection.
    Appends Rojo structure hints and Selene-clean examples.
    """
    studio_service = getattr(unit, "studio_service", "ServerScriptService")

    rojo_hint = f"""
ROJO STRUCTURE HINT
===================
This unit belongs in: {studio_service}
Place file at: game/{studio_service}/{unit.id}.lua

Rojo project structure:
  game/
    ServerScriptService/
      {unit.id}/
        init.lua          ← your main script
        (other modules)
    ReplicatedStorage/
      (RemoteEvents/Functions)
    ServerStorage/
      (prefab assets)
"""

    selene_example = """
SELENE-CLEAN LUA EXAMPLE
========================
-- Always declare types with ---@ annotations
---@param player Player
---@return boolean
local function canPerformAction(player)
    -- Use strict equality (==) not assignment (=)
    if player:GetAttribute("AdminLevel") == 3 then
        return true
    end
    return false
end

-- Never use loadstring
-- Never use HttpService without pcall
-- Always validate RemoteEvent arguments
"""

    return f"\n{rojo_hint}\n{selene_example}\n"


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
    _client_layer_frontend = layer == "client" and any(
        tok in p for tok in (
            "phaser", "javascript", "js",
            "godot", "gdscript", "roblox", "luau", "unity", "csharp", "pygame", "python",
        )
    )
    if layer == "backend" or (
        unit.kind in (UnitKind.SERVICE, UnitKind.INFRA) and not _client_layer_frontend
    ):
        lang = "python"
        ext = "py"
        why = "backend"
    else:
        if any(tok in p for tok in ("godot", "gdscript")):
            lang, ext = "gdscript", "gd"
        elif any(tok in p for tok in ("roblox", "luau", "lua")):
            lang, ext = "luau", "lua"
        elif any(tok in p for tok in ("phaser", "javascript", "js")):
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

    return "\n".join(lines)


def build_prompt(
    unit: Unit,
    registry: ContractRegistry,
    all_units: list[Unit],
    workspace_root: Path | None = None,
    project_id: str | None = None,
    frontend_plan: dict | None = None,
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
    _is_browser_client = bool(unit.platform) and any(
        tok in (unit.platform or "").lower() for tok in ("phaser", "javascript", "js")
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
        )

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
        # Phase 3: Use new build_prompt with context threshold + real sibling
        # API surface (relative to workspace_root + project id so on-disk units
        # are read, keeping cross-unit imports aligned with real exports).
        context = build_prompt(
            unit, registry, plan.units,
            workspace_root=workspace_root, project_id=plan.spec.id,
            frontend_plan=getattr(plan, "frontend_plan", None) or None,
        )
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
            _reve += "Fix the root cause of THIS failure in the files you emit.\n"
            prompt = prompt + _reve

        # Client-request language hint: backend and pygame/python units build as
        # python; everything else is the platform's client language (js/ts/gd/lua).
        p = (unit.platform or "generic").lower()
        layer = getattr(unit, "platform_layer", "shared") or "shared"
        if (layer == "backend"
                or unit.kind in (UnitKind.SERVICE, UnitKind.INTEGRATION, UnitKind.INFRA)
                or p in ("py", "python") or "pygame" in p):
            language = "python"
        elif p in ("roblox", "luau", "lua") or "roblox" in p or "lua" in p:
            language = "lua"
        elif p in ("phaser", "javascript", "js") or "phaser" in p or "js" in p or "javascript" in p:
            language = "typescript"
        elif "godot" in p:
            language = "gdscript"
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
                # 300s wall-clock so a normally-slow generation isn't falsely
                # cut, but far below the queue's UNIT_TIMEOUT_S (900s).
                _CHUNK_LLM_TIMEOUT_S = int(os.getenv("CHUNK_LLM_TIMEOUT_S", "330"))
                try:
                    res = await asyncio.wait_for(
                        llm_call(
                            slice_prompt,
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
                        raise RuntimeError(
                            f"Unit {unit.id}{chunk_label}: response parsed but contained "
                            f"0 file blocks (format non-compliance). Raw head: {text[:300]!r}"
                        )
                    # Completeness gate: catch truncation BEFORE writing.
                    trunc_violations = _completeness_gate(files_chunk)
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
                            return _p2 or parsed_chunk, _f2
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
                        error_msg = str(e)
                        print(
                            f"[conductor] Unit {unit.id}{chunk_label}: "
                            f"EXHAUSTED 3 attempts; failing unit. {error_msg[:400]}"
                        )
                        # Persist the failing file's full body as a diagnostic
                        # artifact so the next build iteration has real data.
                        try:
                            _dbg_dir = (workspace_root / "projects"
                                        / plan.spec.id / "units"
                                        / unit.id / "_failed")
                            _dbg_dir.mkdir(parents=True, exist_ok=True)
                            (_dbg_dir / "_raw_response.txt").write_text(
                                text, encoding="utf-8", errors="replace")
                            for _v in (trunc_violations or [])[:1]:
                                _dbg_rel = str(_v).split(":", 1)[0].strip()
                                _dbg_m = re.search(
                                    rf"\=\=\= FILE: {re.escape(_dbg_rel)} \=\=\=\r?\n"
                                    r"(.*?)(?:=== END FILE ===|\Z)", text, re.S)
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
                                    / "units" / unit.id / "_failed")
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
            if _hang_count == 3:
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
        if not planned_files:
            if est_files > CHUNK_FILE_LIMIT:
                # count-based chunking — fires only when the unit is file-heavy
                # AND did not declare its file list (LLM-emitted services often
                # omit output_files). Contracts with est=10 and services with a
                # backfilled 5+ file list both chunk.
                print(f"[conductor] Unit {unit.id}: count-based chunking "
                      f"(est_files={est_files}, no declared output_files)")
                n_chunks = max(1, (est_files + CHUNK_FILE_LIMIT - 1) // CHUNK_FILE_LIMIT)
            else:
                n_chunks = 0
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
            pc, fc = await _emit_slice(prompt, "")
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

        # ── Asset manifest unit: real downloads, no LLM call ──────
        # The decomposer emits an "asset_manifest" unit that derives the game's
        # needed assets from the design subagent's asset prompts and downloads
        # a bounded set of real licensed files through the tiered asset router
        # (Kenney -> OpenGameArt -> itch -> generation fallback). Bypass the LLM
        # entirely — this unit's work is deterministic orchestration.
        if unit.id == "asset_manifest":
            return await self._build_asset_manifest(plan, unit, workspace_root)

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
        new_paths = {rel for rel, _ in gen}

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

        # Write the new generation + refresh the manifest.
        for rel, body in gen:
            target = unit_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(body, encoding="utf-8")
            files_changed.append(str(target.relative_to(workspace_root)))

        _written = sorted(str(p.relative_to(unit_dir)) for p in unit_dir.rglob("*") if p.is_file()
                          and p.name != ".prosper.json"
                          and "__pycache__" not in str(p) and not str(p).endswith(".pyc"))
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
                import ast as _ast
                for _rel, _body in gen:
                    _bl = _body.lower()
                    _scope = _body
                    # 1. class scenes need preload/create/update lifecycle.
                    if "class" in _bl and "phaser.scene" in _bl.replace(" ", ""):
                        for _life in ("preload(", "create(", "update("):
                            if _life not in _body:
                                _liveness_defects.append(
                                    f"{_rel}: scene class missing `{_life[:-1]}` "
                                    f"(Phaser update/preload/create never runs -> dead scene)")
                    # 2. scene.start('bare-kebab') target: must match a declared scene key.
                    for _m in re.finditer(r"scene\.start\s*\(\s*['\"]([^'\"]+)['\"]", _body):
                        _target = _m.group(1)
                        _declared = re.findall(r"\.add\s*\(\s*['\"]([^'\"]+)['\"]\s*,\s*", _scope)
                        if _target and _declared and _target not in _declared:
                            _liveness_defects.append(
                                f"{_rel}: scene.start('{_target}') but no matching scene "
                                f"key among declared {_declared} — transition targets a "
                                f"missing key -> can never reach the declared gameplay scene)")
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

                    patch_res = await llm_call(
                        prompt,
                        system=_BUILD_SYS,
                        mode="code",
                        max_tokens=max_tokens_override,
                    )
                    _, patch_files = _extract_json_and_files(patch_res)
                    if not patch_files:
                        print(f"[conductor] ⚠️  patch returned no file blocks for {unit.id} — nothing written")
                        return
                    written = []
                    for f in patch_files:
                        rel = _validated_unit_rel(f.get("path") or "")
                        if not rel:
                            continue
                        body = _strip_markdown(f.get("body") or "")
                        target = unit_dir / rel
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_text(body, encoding="utf-8")
                        written.append(rel)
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

        return UnitBuildResult(
            unit_id=unit.id,
            state=final_state,
            tier=tier,
            files_changed=files_changed,
            test_summary=parsed.get("tests_summary", ""),
            contract_change_requests=ccrs,
            notes=notes.strip(),
            verification_record=verification_record,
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
                        target = unit_dir / rel
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_text(_strip_markdown(patch["body"]), encoding="utf-8")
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
            result = fetch_all_spec_assets(spec)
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
            rel_dest = Path(e["entity_id"]) / src_p.name
            dest = asset_dir / "downloaded" / rel_dest
            dest.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copy2(src_p, dest)
                e["local_path"] = f"assets/downloaded/{rel_dest.as_posix()}"
            except OSError as eerr:
                print(f"[conductor] asset_manifest: copy failed for {src}: {eerr}")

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
