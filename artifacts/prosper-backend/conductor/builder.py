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
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, TYPE_CHECKING

from .models import (
    ContractChangeRequest, ProjectPlan, Unit, UnitBuildResult, UnitKind, UnitState,
)
from .orchestrator_client import OrchestratorClient
from .registry import ContractRegistry

if TYPE_CHECKING:
    from core.game_verifier import GameVerifier, GameVerifyResult
    from core.design_subagent import DesignSubagent
    from core.game_test_patcher import build_patch_context

# Phase 3: Context threshold
FILE_COUNT_THRESHOLD = 50  # roughly tier 1/2 boundary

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


def _extract_json_and_files(text: str) -> tuple[dict, list[dict]]:
    """v2: Parse JSON header + FILE blocks. Falls back to old JSON-only format."""
    # Strategy 0 (v2): JSON header → FILE blocks
    end_json = text.find("\n=== FILE:")
    if end_json == -1:
        end_json = text.find("\r\n=== FILE:")

    if end_json != -1:
        # Parse the JSON header
        json_part = text[:end_json].strip()
        if json_part.startswith("```") and json_part.endswith("```"):
            json_part = json_part[3:-3].strip()
        if json_part.startswith("```json"):
            json_part = json_part[7:].strip()
        if json_part.endswith("```"):
            json_part = json_part[:-3].strip()

        header = json.loads(json_part)
        # Extract FILE blocks from the rest
        file_blocks = _extract_file_blocks(text[end_json:])
        return header, file_blocks

    # Fallback: old JSON format with files[] inside
    parsed = _extract_json(text)
    files = parsed.pop("files", [])
    return parsed, files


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


def build_prompt(unit: Unit, registry: ContractRegistry, all_units: list[Unit]) -> str:
    """
    Phase 3: Context threshold + platform-specific injection.
    """
    if len(all_units) <= FILE_COUNT_THRESHOLD:
        # Current behavior: inject full sibling source
        context = inject_full_sibling_source(unit, all_units)
    else:
        # Above threshold: contracts only
        context = registry.bundle_for_unit(unit)

    # Roblox: always append Rojo structure hint + Selene-clean examples
    if unit.platform == "roblox":
        context += roblox_context_block(unit)

    return context


def inject_full_sibling_source(unit: Unit, all_units: list[Unit]) -> str:
    """
    Inject full source code of sibling units (current behavior for small builds).
    """
    # This is a simplified version - in practice would read from workspace
    sibling_context = ""
    for sibling in all_units:
        if sibling.id == unit.id:
            continue
        # In real implementation, would read files from workspace
        sibling_context += f"\n-- Sibling unit: {sibling.id} --\n"
        sibling_context += f"-- (source would be injected here in full implementation)\n"
    return sibling_context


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
        # Phase 3: Use new build_prompt with context threshold
        context = build_prompt(unit, registry, plan.units)
        contracts_in_blob = registry.bundle_for_unit(unit.contracts_in) or "(none)"
        threat_notes = getattr(unit, "notes", "") or "No threat model specified — apply general OWASP Top 10 mitigations."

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
        )

        language = (
            "python"
            if unit.kind in (UnitKind.SERVICE, UnitKind.INTEGRATION, UnitKind.INFRA)
            else "typescript"
        )

        # Retry loop — up to 3 attempts with escalating prompts
        import time as _time
        text = ""
        for attempt in range(3):
            res = self.client.code(task=prompt, language=language, run=False)
            text = res.get("response") or res.get("code") or res.get("output") or json.dumps(res)
            tokens_used = res.get("usage", {}).get("total_tokens", 0) or len(text) // 4
            print(f"[conductor] Unit {unit.id}: attempt {attempt+1}/3, {len(text)} chars, ~{tokens_used} tokens")
            try:
                parsed, raw_files = _extract_json_and_files(text)
                if parsed.pop("_salvaged", False):
                    print(f"[conductor] Unit {unit.id}: salvaged {len(raw_files)} files from truncated response")
                break
            except Exception as e:
                if attempt >= 2:
                    raise RuntimeError(
                        f"Unit {unit.id}: builder returned non-JSON after 3 attempts: {e}\nRaw: {text[:800]}"
                    ) from e
                print(f"[conductor] Unit {unit.id}: JSON parse failed (attempt {attempt+1}/3), retrying...")
                # Escalate: ask for shorter response
                prompt = prompt + f"\n\nPREVIOUS ATTEMPT FAILED. Return SHORTER response. Error: {e}"
                _time.sleep(2 ** attempt)

        # ── Security checklist logging ──────────────────────
        sec = parsed.get("security_checklist") or {}
        failed_checks = [k for k, v in sec.items() if k != "notes" and v is False]
        if failed_checks:
            print(f"[conductor] ⚠️  Unit {unit.id} FAILED security checks: {failed_checks}")
            if sec.get("notes"):
                print(f"[conductor]    notes: {sec['notes']}")

        # ── Write files ──────────────────────────────────────
        unit_dir = workspace_root / "projects" / plan.spec.id / "units" / unit.id
        unit_dir.mkdir(parents=True, exist_ok=True)
        files_changed: list[str] = []
        for f in raw_files:
            rel  = (f.get("path") or "").lstrip("/")
            body = f.get("body") or ""
            if not rel or ".." in rel.split("/"):
                continue
            target = unit_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(body, encoding="utf-8")
            files_changed.append(str(target.relative_to(workspace_root)))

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

        # ── Game Verifier + Patch Loop (only for GameSystemUnit with verify_after_build=True) ─────
        is_game_unit = hasattr(unit, "verify_after_build") and getattr(unit, "verify_after_build", False)
        patch_budget = getattr(unit, "patch_budget", 12) if is_game_unit else 0

        if is_game_unit and patch_budget > 0:
            notes = await self._run_verifier_and_patch_loop(
                unit=unit,
                plan=plan,
                unit_dir=unit_dir,
                files_changed=files_changed,
                raw_files=raw_files,
                notes=notes,
                patch_budget=patch_budget,
                workspace_root=workspace_root,
            )

        return UnitBuildResult(
            unit_id=unit.id,
            state=UnitState.AWAITING_REVIEW,
            files_changed=files_changed,
            test_summary=parsed.get("tests_summary", ""),
            contract_change_requests=ccrs,
            notes=notes.strip(),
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
                        target.write_text(patch["body"], encoding="utf-8")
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
        """Extract FILE blocks from patch response."""
        import re
        blocks = []
        pattern = r"=== FILE:\s*([^\n=]+)\s*===\s*```(\w+)?\s*\n(.*?)\n```"
        for match in re.finditer(pattern, raw, re.DOTALL):
            path = match.group(1).strip()
            lang = match.group(2) or ""
            body = match.group(3).strip()
            if path and body:
                blocks.append({"path": path, "body": body})
        return blocks
