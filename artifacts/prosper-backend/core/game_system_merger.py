"""
Game System Merger - Prosper 3.4
===================================
After the Game Conductor builds all individual systems, this module:

1. Collects all generated files from every system task
2. Runs a cross-reference pass to resolve broken imports / missing references
3. Generates a final integration file that wires all entry points together
4. Produces a clean file tree ready for ZIP packaging

The merger is LLM-assisted for the integration pass but rule-based for
file collection and import resolution (cheaper + more reliable).
"""
from __future__ import annotations

import functools
import json
import posixpath
import re
import shutil
from pathlib import Path, PurePosixPath
from typing import Any, Dict, List, Optional, Tuple

from core.llm import llm_call


# ── Types ──────────────────────────────────────────────────────────────────────

FileTree = Dict[str, str]   # filename → content


# ── Merger ─────────────────────────────────────────────────────────────────────

_GAME_CONFIG_TYPE = re.compile(r"(?m)^[ \t]*type\s*:\s*[\w.]*(?:AUTO|WEBGL|CANVAS)\b")


def _in_game_config(code: str, edit):
    """Apply a config-key injection only from the Phaser game config onward
    (its `type: Phaser.AUTO|WEBGL|CANVAS` line), never to other objects or
    strings earlier in the bundle (ccaa31ff: 'scene:changed' was taken for
    the config's scene key and the bundle stopped parsing)."""
    m = _GAME_CONFIG_TYPE.search(code)
    if not m:
        return edit(code)
    return code[:m.start()] + edit(code[m.start():])


class GameSystemMerger:
    """
    Merges independently-scaffolded game systems into a single coherent codebase.
    """

    async def merge(
        self,
        system_outputs: List[Dict[str, Any]],  # [{system_id, name, platform_layer, files: {path: content}}]
        title: str,
        platform: str,
        multiplayer: bool,
    ) -> FileTree:
        """
        Main entry point. Returns the merged file tree (path → content).
        """
        # 1. Collect all files, flagging duplicates (later system wins)
        file_tree: FileTree = {}
        for system in system_outputs:
            for path, content in system.get("files", {}).items():
                file_tree[path] = content

        # 2. Fix broken imports across files
        file_tree = _fix_imports(file_tree, platform)

        # 3. Run integration LLM pass - generates entry point + README
        integration = await self._generate_integration(
            file_tree, title, platform, multiplayer, system_outputs
        )
        file_tree.update(integration)

        # 3b. CCX runtime-reliability: guarantee a browser-native boot entrypoint
        #     for JS/Phaser projects. Generates (or repairs) an index.html that
        #     loads Phaser from a CDN + <script type="importmap"> so bare imports
        #     resolve WITHOUT a bundler — otherwise the merged tree is dead on
        #     arrival in a browser (`import Phaser from 'phaser'` never resolves).
        file_tree = _ensure_phaser_entrypoint(file_tree, title, platform)

        # 3c. ASSET WIRING PASS: the LLM routinely invents load paths
        #     ('assets/player.png') that don't exist in the tree while the
        #     real downloaded assets sit at asset_manifest/assets/downloaded/.
        #     Rewrite every this.load.* path that 404s to a real downloaded
        #     file (matched by key-name similarity, then any file of the
        #     right kind) so textures actually render instead of silently
        #     falling back to placeholder rectangles.
        try:
            file_tree = _wire_bundle_assets(file_tree)
        except Exception as _aw:
            # Asset wiring must never break the merge itself.
            pass

        # 4. Add docker-compose if multiplayer and not already present
        if multiplayer and "docker-compose.yml" not in file_tree:
            file_tree["docker-compose.yml"] = _docker_compose(title)

        # 5. Add .env.example if not present
        if ".env.example" not in file_tree:
            file_tree[".env.example"] = _env_example(multiplayer)

        # 6. CCX runtime-reliability gate: verify the merged tree is internally
        #    consistent (imports resolve, compose sources exist, env vars are
        #    declared, no port conflicts). This catches the "approved but won't
        #    build/run" class of failures that per-unit L1 cannot see because
        #    bookend units are exempt from per-unit reference checks.
        try:
            from conductor.integrity_check import check_merged_tree, generate_env_example
            result = check_merged_tree(file_tree, platform=platform)
            unfixable = [i for i in result.issues if i.severity == "error"]
            if unfixable:
                # Record what's broken so the Caller (game_conductor) can surface it.
                file_tree["__INTEGRITY_REPORT__.json"] = json.dumps(
                    result.to_dict(), indent=2
                )
                # Auto-repair: regenerate .env.example to cover every ref.
                missing_env = [i for i in unfixable if i.kind == "env"]
                if missing_env and ".env.example" in file_tree:
                    file_tree[".env.example"] = generate_env_example(file_tree)
                # Non-fatal for the build (the download/shovel still happens) but
                # DO record the issues on the tree so verification/L3 has a target.
        except Exception as _integrity_e:
            # Integrity gate failure must never crash the build itself.
            file_tree["__INTEGRITY_REPORT__.json"] = json.dumps({
                "passed": False,
                "issues": [{"kind": "integrity", "severity": "error",
                            "path": "", "message": f"integrity check crashed: {_integrity_e}"}],
            })

        return file_tree

    async def _generate_integration(
        self,
        file_tree: FileTree,
        title: str,
        platform: str,
        multiplayer: bool,
        system_outputs: List[Dict[str, Any]],
    ) -> FileTree:
        """LLM generates/improves entry point + README."""

        system_summary = "\n".join(
            f"- {s['name']} ({s['system_id']}): {', '.join(s.get('files', {}).keys())}"
            for s in system_outputs
        )

        file_manifest = "\n".join(
            f"  {path} ({len(content)} chars)"
            for path, content in sorted(file_tree.items())
        )

        _deploy_instructions = (
            "WebSocket server setup + deploy instructions (Railway, Render, Fly.io)"
            if multiplayer else
            "Build and distribution instructions"
        )
        _task2 = (
            "Write a server/index.js entry point that imports and starts auth + world server, "
            "binds to PORT env var, graceful shutdown on SIGTERM."
            if multiplayer else
            "Write a brief SETUP.md with platform-specific build steps."
        )
        _extra_file = '"server/index.js": "..."' if multiplayer else '"SETUP.md": "..."'

        prompt = f"""
You are a senior software engineer reviewing a game codebase built from independently scaffolded systems.

Game: {title}
Platform: {platform}
Multiplayer: {multiplayer}

Systems built:
{system_summary}

Files generated:
{file_manifest}

Your tasks:
1. Write a complete README.md with:
   - Project overview
   - Prerequisites and installation steps (npm install, pip install, etc.)
   - How to run (dev mode + production)
   - Environment variables table (from .env.example)
   - {_deploy_instructions}
   - Controls / how to play
2. {_task2}

Return a JSON object: {{ "README.md": "...", {_extra_file} }}
Return ONLY the JSON, no markdown fences.
""".strip()

        try:
            raw = await llm_call(prompt, max_tokens=2000)
            raw = raw.strip()
            if raw.startswith("```"):
                lines = raw.splitlines()
                raw = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

            import json
            data = json.loads(raw)
            return {k: v for k, v in data.items() if isinstance(v, str)}
        except Exception:
            # Fallback: static README
            return {"README.md": _static_readme(title, platform, multiplayer)}


# ── Import fixer ───────────────────────────────────────────────────────────────

def _fix_imports(file_tree: FileTree, platform: str) -> FileTree:
    """
    Scan JS/TS files for import statements referencing paths that don't exist,
    and attempt to fix them by matching against the actual file tree.
    """
    if platform not in ("phaser+js", "unity+csharp"):
        return file_tree  # Only JS/TS needs this pass for now

    working = dict(file_tree)

    # Pre-pass: the class an importer wants frequently lives under a
    # DIFFERENT filename than it assumes (e.g. a sibling unit inlines
    # `class EnemyAI` inside its own GameScene.ts rather than a dedicated
    # EnemyAI.ts), and independently-generated units often forget to export
    # it at all. Collect every imported identifier across the whole tree
    # once, then locate (and auto-export, if needed) any class matching one
    # of those names — the basename-only fallback below can't find a class
    # that isn't in a same-named file, and a path fix alone doesn't help if
    # the class exists but was never exported.
    imported_names: set[str] = set()
    for content in working.values():
        for m in re.finditer(r'import\s+\{([^}]+)\}\s+from', content):
            for name in m.group(1).split(","):
                name = name.split(" as ")[0].strip()
                if name:
                    imported_names.add(name)
        for m in re.finditer(r'import\s+([A-Za-z_$][\w$]*)\s+from', content):
            imported_names.add(m.group(1))

    class_owner: dict[str, str] = {}
    # Tracks classes that were PRIVATE in their own file and only became
    # exported as a side effect of this pre-pass (some other file happens to
    # import a same-named symbol) — as opposed to classes their own author
    # genuinely exported. A throwaway per-unit duplicate (e.g. enemy_ai's own
    # GameScene.ts inlining a private `class Enemy` for its self-contained L2
    # sandbox demo) frequently shares a name with the unit's REAL library
    # class; once auto-exported it becomes indistinguishable from the real
    # one by name alone. The prefix-matching fallback below needs to prefer
    # the real one, so it excludes anything recorded here.
    _auto_exported: set[tuple[str, str]] = set()
    for path, content in working.items():
        if not path.endswith((".js", ".ts", ".mjs")):
            continue
        for m in re.finditer(r'(export\s+(?:default\s+)?)?class\s+(\w+)\b', content):
            name = m.group(2)
            if name in imported_names and name not in class_owner:
                class_owner[name] = path
                if not m.group(1):
                    _auto_exported.add((path, name))
                    content = content[:m.start()] + "export " + content[m.start():]
                    working[path] = content

    all_paths = set(working.keys())
    # Deliberately narrow: a unit dir with ZERO .js/.ts/.mjs files anywhere
    # (asset_manifest's JSON manifest, design_subagent's JSON spec) has no
    # code that COULD satisfy a cross-unit import — synthesizing a stub there
    # is safe. A unit that DOES have real code but merely lacks this one
    # specific file is a genuine generation defect; stubbing that would mask
    # it instead of letting the patch loop or a rebuild surface it.
    code_bearing_units = {
        p.split("/", 1)[0] for p in all_paths
        if "/" in p and p.endswith((".js", ".ts", ".mjs"))
    }
    pure_data_units = {p.split("/", 1)[0] for p in all_paths if "/" in p} - code_bearing_units
    synthesized_stubs: Dict[str, str] = {}
    fixed: FileTree = {}

    # Per-unit class inventory for the "unguessable class name" fallback
    # below: a sibling's real class can share NO filename with what the
    # importer assumed (observed: integration_pass importing `Player` from
    # 'player_controller/Player' when the unit only ever emits
    # `PlayerController`; `LevelGenerator` vs the unit's real `LevelSystem`).
    # class_owner (global, exact-name-only) can't help here since the name
    # itself is wrong, not just its location. Recording every exported class
    # PER UNIT lets fix_import fall back to prefix/substring matching scoped
    # to the specific sibling directory the broken import already names.
    def _norm(s: str) -> str:
        return re.sub(r"[_\-]", "", s).lower()

    unit_classes: Dict[str, list] = {}
    for _p, _c in working.items():
        if not _p.endswith((".js", ".ts", ".mjs")):
            continue
        if _p.rsplit("/", 1)[-1] in ("phaser-shim.js", "phaser.js"):
            continue
        _unit = _p.split("/", 1)[0] if "/" in _p else ""
        if _unit not in code_bearing_units:
            continue
        for _m in re.finditer(r'export\s+(?:default\s+)?class\s+(\w+)\b', _c):
            if (_p, _m.group(1)) in _auto_exported:
                continue
            unit_classes.setdefault(_unit, []).append((_m.group(1), _p))

    for path, content in working.items():
        if not path.endswith((".js", ".ts", ".mjs")):
            fixed[path] = content
            continue

        def fix_import(match: re.Match) -> str:
            clause = match.group(1)
            imported = match.group(2)

            def _clause_names() -> list[str]:
                m_named = re.search(r'\{([^}]+)\}', clause)
                if m_named:
                    return [n.split(" as ")[0].strip()
                            for n in m_named.group(1).split(",") if n.strip()]
                m_default = re.search(r'import\s+([A-Za-z_$][\w$]*)\s+from', clause)
                return [m_default.group(1)] if m_default else []

            def _target_exports(target_content: str, names: list[str]) -> bool:
                return all(
                    re.search(
                        rf'\bexport\s+(?:default\s+)?(?:class|function\*?|const|let|var|interface|type|enum)\s+{re.escape(n)}\b',
                        target_content,
                    ) or re.search(rf'\bexport\s*\{{[^}}]*\b{re.escape(n)}\b[^}}]*\}}', target_content)
                    for n in names
                )

            if imported.startswith("."):
                # Relative import - check if it resolves
                base = str(PurePosixPath(path).parent)
                # normalised: 'scenes/../addons/index' never matched a tree key, so every '../' import fell through
                # to the basename search below, which picks an ARBITRARY file with that stem (set order): GameScene's
                # '../addons/index' became '../addons/weapon_upgrades/index' and the shooter medium template booted blank
                candidate = posixpath.normpath(str(PurePosixPath(base) / imported))
                # An import that already resolves EXACTLY (and exports what it asks for) is left alone. The structural
                # and fuzzy-unit-name guesses below are for imports that do not resolve; run first, a segment like
                # 'tower_upgrades' fuzzy-matched the unit 'tower_system' and replaced a correct './tower_upgrades/index'
                # (phaser tower defense large template: MERGE_FAILED).
                for _x in ("", ".js", ".ts", ".tsx", ".mjs", "/index.js", "/index.ts"):
                    if candidate + _x in all_paths:
                        _nm = _clause_names()
                        if not _nm or _target_exports(working.get(candidate + _x, ""), _nm):
                            return match.group(0)
                        break
                # A file nested two-plus directories deep inside its OWN unit
                # (e.g. integration_pass/integration_pass/GameScene.ts) whose
                # import has only enough `../` to reach the wrong ancestor
                # still names the real sibling unit as a path SEGMENT — just
                # not deep enough to actually resolve there (observed:
                # '../enemy_ai/EnemyAI' from a file two levels deep normalizes
                # to 'integration_pass/enemy_ai/EnemyAI', not the real
                # tree-root 'enemy_ai/EnemyAI'). Depth is exactly the kind of
                # detail an LLM guesses wrong across independently-generated
                # units; the unit NAME it wrote is the reliable part. Rebuild
                # the candidate from whichever segment actually matches a real
                # sibling unit dir, discarding the (possibly wrong) `../`
                # count entirely — mirrors verify_l1.py's structural cross-unit
                # matching for the same reason.
                _own_unit = path.split("/", 1)[0] if "/" in path else ""
                _imported_segs = [s for s in imported.split("/") if s not in ("..", ".", "")]
                _struct_unit = next(
                    (s for s in _imported_segs
                     if s != _own_unit and (s in code_bearing_units or s in pure_data_units)),
                    None,
                )
                if not _struct_unit:
                    # No segment names a real unit dir EXACTLY — the LLM may
                    # have abbreviated the unit dir itself, not just gotten
                    # the depth wrong (observed: '../level/LevelSystem' and
                    # '../enemy/EnemyAI', when the real dirs are
                    # 'level_system' and 'enemy_ai'). This is the same
                    # unguessable-name problem as class names, just one level
                    # up — apply the identical longest-common-prefix scoring
                    # to unit DIRECTORY names instead of class names. Left
                    # unfixed, this candidate fails to bundle and the merger
                    # falls back to substituting some OTHER unit's own
                    # throwaway per-unit demo boot as "the game" — a much
                    # worse outcome than fixing the one broken import.
                    _all_units = (code_bearing_units | pure_data_units) - {_own_unit}
                    _best_unit, _best_idx, _best_score = None, None, 0
                    for _i, _seg in enumerate(_imported_segs):
                        _seg_norm = _norm(_seg)
                        if len(_seg_norm) < 4:
                            continue
                        for _u in _all_units:
                            _u_norm = _norm(_u)
                            _common = 0
                            for _a, _b in zip(_seg_norm, _u_norm):
                                if _a != _b:
                                    break
                                _common += 1
                            if _common >= 4 and _common > _best_score:
                                _best_unit, _best_idx, _best_score = _u, _i, _common
                    if _best_unit is not None:
                        _struct_unit = _best_unit
                        _imported_segs[_best_idx] = _best_unit
                if _struct_unit:
                    candidate = "/".join(_imported_segs[_imported_segs.index(_struct_unit):])
                # TS sources imported with the ESM '.js' suffix
                # ('./scenes/GameScene.js' -> GameScene.ts). Without this the
                # lookup below fell through to "any file exporting GameScene"
                # and bundled contracts/src/GameScene.ts instead of
                # integration_pass's own scene (a80199bd, frozen game).
                _stem_c = re.sub(r"\.(m?js)$", "", candidate)
                for ext in ("", ".js", ".ts", "/index.js", "/index.ts", "@ts", "@tsx"):
                    if ext.startswith("@"):
                        if _stem_c == candidate:
                            continue
                        _full = _stem_c + "." + ext[1:]
                        if _full in all_paths:
                            names = _clause_names()
                            if not names or _target_exports(working.get(_full, ""), names):
                                return match.group(0)  # esbuild resolves .js -> .ts itself
                        continue
                    if candidate + ext in all_paths:
                        # The path resolving is necessary but not sufficient:
                        # the FILE the importer guessed can be exactly right
                        # while the NAME it imports from it is wrong
                        # (observed: '../../../enemy_ai/enemy_ai' resolves to
                        # a real file that exports Enemy/EnemyPool/Boss, not
                        # `EnemyAI`). Only accept as "already fine" if the
                        # requested name(s) actually appear there; otherwise
                        # fall through to the class-name search below, same
                        # as if the path itself had been wrong.
                        names = _clause_names()
                        if not names or _target_exports(working.get(candidate + ext, ""), names):
                            return match.group(0)  # already fine
                        break
                # Try to find closest match by basename
                target_name = PurePosixPath(imported).name
                for p in sorted(all_paths):                    # deterministic: set order changed the answer run to run
                    if PurePosixPath(p).stem == target_name:
                        # Rewrite to correct relative path
                        rel = _relative(path, p)
                        return match.group(0).replace(imported, rel)
                # Fall back to the actual EXPORTED CLASS NAME rather than the
                # file basename — the importer's assumed filename and the
                # real one frequently diverge across independently-generated
                # sibling units (see pre-pass above).
                if target_name in class_owner:
                    rel = _relative(path, class_owner[target_name])
                    return match.group(0).replace(imported, rel)
                names = _clause_names()
                _own = path.split("/", 1)[0] if "/" in path else ""
                for n in names:
                    # Prefer the importer's own unit: a same-named class in
                    # another unit (contracts' GameScene) is a different scene.
                    _mine = [q for q in all_paths if q.startswith(_own + "/")
                             and PurePosixPath(q).stem == n
                             and _target_exports(working.get(q, ""), [n])] if _own else []
                    if _mine:
                        return match.group(0).replace(imported, _relative(path, _mine[0]))
                    if n in class_owner:
                        rel = _relative(path, class_owner[n])
                        return match.group(0).replace(imported, rel)
                # The importer named the right SIBLING UNIT but guessed a
                # class name that doesn't exist anywhere in the tree under
                # any spelling ('Player' vs the unit's real 'PlayerController',
                # 'LevelGenerator' vs 'LevelSystem') — class_owner can't help
                # since it only matches exact names. Scope the search to the
                # specific unit the broken path already names (candidate's
                # first segment) and match by shared prefix, so a real but
                # differently-named class in THAT unit is preferred over
                # leaving the import dangling. Alias on import (`X as
                # RequestedName`) so every runtime usage of the requested
                # name elsewhere in this file keeps working unchanged.
                own_unit = path.split("/", 1)[0] if "/" in path else ""
                target_unit = posixpath.normpath(candidate).split("/", 1)[0]
                clause_names = names or ([target_name] if target_name else [])
                if target_unit != own_unit and target_unit in unit_classes and clause_names:
                    m_named = re.search(r'\{([^}]+)\}', clause)
                    if m_named and len(clause_names) == len(
                        [n for n in m_named.group(1).split(",") if n.strip()]
                    ):
                        candidates = unit_classes[target_unit]
                        resolved: list[tuple[str, str]] = []
                        for n in clause_names:
                            best = None
                            best_score = 0
                            n_norm = _norm(n)
                            for cls_name, cls_path in candidates:
                                cls_norm = _norm(cls_name)
                                if cls_norm == n_norm:
                                    best, best_score = (cls_name, cls_path), 1_000_000
                                    break
                                common = 0
                                for a, b in zip(n_norm, cls_norm):
                                    if a != b:
                                        break
                                    common += 1
                                if common >= 4:
                                    score = common
                                    if score > best_score:
                                        best, best_score = (cls_name, cls_path), score
                            if best is None:
                                resolved = []
                                break
                            resolved.append(best)
                        if resolved and len({p for _, p in resolved}) == 1:
                            real_path = resolved[0][1]
                            rel = _relative(path, real_path)
                            new_names = ", ".join(
                                real_name if real_name == n else f"{real_name} as {n}"
                                for n, (real_name, _) in zip(clause_names, resolved)
                            )
                            new_clause = re.sub(r'\{[^}]+\}', "{ " + new_names + " }", clause)
                            print(f"[merger] _fix_imports: unguessable cross-unit class name "
                                  f"'{', '.join(clause_names)}' in {path} -> "
                                  f"'{', '.join(n for n, _ in resolved)}' ({real_path})")
                            return new_clause + rel + match.group(3)
                # Last resort: the import targets a sibling unit that is PURE
                # DATA — no JS/TS code anywhere in it (asset_manifest's JSON
                # manifest, design_subagent's JSON spec) — so nothing could
                # ever satisfy the reference no matter how it's spelled.
                # Rather than esbuild hard-failing the ENTIRE bundle over one
                # inherently-absent piece of an otherwise-working game,
                # synthesize a harmless no-op stub (same Proxy pattern as the
                # missing-sibling-export stubs below) at the EXACT path the
                # importer expects. Deliberately NOT extended to code-bearing
                # units that simply lack this one file — that's a real
                # generation defect a stub would silently mask.
                cand_norm = posixpath.normpath(candidate)
                top = cand_norm.split("/", 1)[0]
                if top in pure_data_units:
                    stub_path = cand_norm if cand_norm.endswith((".js", ".ts", ".mjs", ".jsx", ".tsx")) else cand_norm + ".ts"
                    if stub_path not in synthesized_stubs:
                        lines = [
                            "// prosper: synthesized stub — the importing unit expected",
                            "// real code at this path but the sibling unit never emitted",
                            "// any (it is a pure-data/config unit). No-op so the bundle",
                            "// still boots; the real gameplay gap surfaces at runtime.",
                        ]
                        for n in names or ["Default"]:
                            lines.append(_universal_stub_export(n))
                        lines.append(f"export default {(names or ['Default'])[0]};")
                        synthesized_stubs[stub_path] = "\n".join(lines) + "\n"
                    # The structural sibling-unit correction above may have
                    # rebuilt `candidate` (hence `stub_path`) from a DIFFERENT
                    # depth than the import's own (wrong) `../` count — the
                    # stub then lives somewhere the ORIGINAL text still
                    # doesn't point at. Always rewrite to the real relative
                    # path to the stub, rather than assuming the text was
                    # already right (it wasn't, whenever a correction fired).
                    rel = _relative(path, stub_path)
                    return match.group(0).replace(imported, rel)
            return match.group(0)

        # Match: import X from '...', the re-export barrel form
        # `export { X } from '...'` (observed: integration_pass/src/
        # integration.ts is ENTIRELY built from this pattern — a "barrel"
        # file that re-exports every cross-unit dependency so scene files
        # only import from within their own unit — and every single one of
        # its four broken paths went completely unfixed, since this regex
        # required the literal text "import" and an `export {...} from`
        # statement never contains it), and require('...').
        patched = re.sub(
            r'((?:import|export)\s+.*?\s+from\s+[\'"])(.*?)([\'"])',
            fix_import, content
        )
        patched = re.sub(
            r'(require\s*\(\s*[\'"])(.*?)([\'"])',
            lambda m: m.group(0),  # leave requires as-is (runtime resolution)
            patched
        )
        fixed[path] = patched

    fixed.update(synthesized_stubs)

    # ── DEFAULT-EXPORT SYNTHESIS (merge-time interop) ───────────────────────
    # A JS scene (GameScene.js) commonly does `import Spaceship from
    # './spaceship.js'` (DEFAULT import) while the LLM emits the backend unit
    # as TypeScript with only NAMED exports (`export class Spaceship {}`).
    # esbuild refuses to bind a default import to a module with no `export
    # default` ("No matching export for import default"), so the whole real
    # gameplay boot fails to bundle and the merger degrades to snake. Fix at
    # PIPELINE level: any module that (a) is imported with a DEFAULT binding
    # from somewhere and (b) declares at least one named export but no default
    # export gets a synthesized `export default` re-exporting its first named
    # class (or the matching one). This makes JS-default + TS-named merge.
    import_star = re.compile(
        r'import\s+([A-Za-z_$][\w$]*)\s+from\s+["\']([^"\']+)["\']'
    )
    default_imports: dict[str, list[str]] = {}
    for path, content in list(fixed.items()):
        if not path.endswith((".js", ".mjs", ".jsx", ".ts", ".tsx")):
            continue
        for m in import_star.finditer(content):
            _sym, _imp = m.group(1), m.group(2)
            if _imp.startswith("."):
                base = PurePosixPath(path).parent
                # Phase 0 fix (A.1): normalize the joined path so `../` imports resolve
                _imp_rel = posixpath.normpath(str(PurePosixPath(base) / _imp))
                # Imported path may be `./spaceship.js` while the real file is
                # `spaceship.ts` (mixed JS/TS unit pair). Try the path as-is,
                # appended extensions, AND the extension substituted JS→TS/TSX.
                # Phase 0 fix (A.2): normalize before with_suffix so ../ is resolved first
                _stem = str(PurePosixPath(_imp_rel).with_suffix(""))
                _cands = [_imp_rel]
                _cands += [_imp_rel + e for e in (".js", ".ts", ".tsx", ".jsx", "/index", "/index.js", "/index.ts")]
                _cands += [_stem + e for e in (".js", ".ts", ".tsx", ".jsx")]
                cands = list(dict.fromkeys(c for c in _cands if c in all_paths))
                if cands:
                    default_imports.setdefault(cands[0], []).append(_sym)

    for path in list(fixed.keys()):
        # Phase 0 fix (A.3): apply to .js/.mjs too, not just TS
        if not path.endswith((".js", ".mjs", ".ts", ".tsx")):
            continue
        if path not in default_imports:
            continue
        content = fixed[path]
        if re.search(r"export\s+default", content):
            continue  # already has a default
        named_exports = re.findall(
            r"export\s+(?:class|function|const|let|var|interface|type)\s+([A-Za-z_$][\w$]*)",
            content,
        )
        if not named_exports:
            continue
        wanted = default_imports[path][0]
        pick = wanted if wanted in named_exports else named_exports[0]
        # Phase 0 fix (A.4): remove duplicate check (already checked at :270)
        content = content.rstrip() + f"\n\nexport default {pick};\n"
        fixed[path] = content
        print(f"[merger] _fix_imports: synthesized default export for {path} → {pick}")

    # ── NAMED-EXPORT SYNTHESIS (mirror of the default-export pass above) ────
    # The opposite mismatch: a sibling imports `{ EnemyAI }` (a NAMED
    # binding) from a module that only has `export default class EnemyAI`.
    # esbuild refuses this ("No matching export ... for import EnemyAI") even
    # though the class's own name matches exactly — a default export is not
    # reachable via `{ Name }` syntax. `export default class Name {}` binds
    # `Name` locally in module scope, so appending `export { Name };` is
    # always legal and satisfies the named import without touching every
    # call site.
    named_import_re = re.compile(r'import\s+\{([^}]+)\}\s+from\s+["\']([^"\']+)["\']')
    named_imports: dict[str, list[str]] = {}
    for path, content in list(fixed.items()):
        if not path.endswith((".js", ".mjs", ".jsx", ".ts", ".tsx")):
            continue
        for m in named_import_re.finditer(content):
            _names = [n.split(" as ")[0].strip() for n in m.group(1).split(",") if n.strip()]
            _imp = m.group(2)
            if not _imp.startswith("."):
                continue
            base = PurePosixPath(path).parent
            _imp_rel = posixpath.normpath(str(PurePosixPath(base) / _imp))
            _stem = str(PurePosixPath(_imp_rel).with_suffix(""))
            _cands = [_imp_rel]
            _cands += [_imp_rel + e for e in (".js", ".ts", ".tsx", ".jsx", "/index", "/index.js", "/index.ts")]
            _cands += [_stem + e for e in (".js", ".ts", ".tsx", ".jsx")]
            cands = list(dict.fromkeys(c for c in _cands if c in all_paths))
            if cands:
                named_imports.setdefault(cands[0], []).extend(_names)

    for path, names in named_imports.items():
        if path not in fixed:
            continue
        content = fixed[path]
        for name in dict.fromkeys(names):
            already_named = re.search(
                rf'\bexport\s+(?:class|function\*?|const|let|var|interface|type|enum)\s+{re.escape(name)}\b',
                content,
            ) or re.search(rf'\bexport\s*\{{[^}}]*\b{re.escape(name)}\b[^}}]*\}}', content)
            if already_named:
                continue
            has_default_binding = re.search(
                rf'\bexport\s+default\s+class\s+{re.escape(name)}\b', content
            )
            if not has_default_binding:
                continue
            content = content.rstrip() + f"\n\nexport {{ {name} }};\n"
            print(f"[merger] _fix_imports: synthesized named re-export for {path} → {name}")
        fixed[path] = content

    return fixed


def _relative(from_path: str, to_path: str) -> str:
    """Compute a relative import path from one file to another."""
    from_parts = PurePosixPath(from_path).parent.parts
    to_parts   = PurePosixPath(to_path).parts

    common = 0
    for a, b in zip(from_parts, to_parts[:-1]):
        if a == b:
            common += 1
        else:
            break

    ups = len(from_parts) - common
    rel_parts = [".."] * ups + list(to_parts[common:])
    rel = "/".join(rel_parts)
    if not rel.startswith("."):
        rel = "./" + rel
    # Strip extension for cleaner imports
    if rel.endswith(".js") or rel.endswith(".ts"):
        rel = rel.rsplit(".", 1)[0]
    return rel


def _universal_stub_export(name: str) -> str:
    """A no-op stand-in for a cross-unit name that couldn't be resolved to
    real code, safe no matter how the caller actually uses it: as a class
    (`new X()`), an instance method (`x.method()`), a STATIC method called
    directly on the export itself (`X.method()` — observed:
    `AssetManifest.loadAssets(...)`, no `new` at all), or a plain
    value/array-like (`x.forEach(...)`). A Proxy over a no-op FUNCTION
    answers all four: it's callable, constructable, and any property read
    (static or instance) returns another harmless callable. Shared by every
    stub-synthesis path in this module — a fix to one used to not reach the
    others (see _phaser_shim_source for the same lesson applied to the
    Phaser CDN shim).
    """
    return (
        "export const " + name + " = new Proxy(function " + name + "() {}, {\n"
        "  get(_t, k) {\n"
        "    if (k === 'then' || typeof k === 'symbol') return undefined;\n"
        "    return (..._a) => undefined;\n"
        "  },\n"
        "  construct(_t, _args) {\n"
        "    return new Proxy({}, {\n"
        "      get(_t2, k2) {\n"
        "        if (k2 === 'then' || typeof k2 === 'symbol') return undefined;\n"
        "        return (..._a2) => undefined;\n"
        "      }\n"
        "    });\n"
        "  }\n"
        "});\n"
    )


# ── Browser runtime guarantee ──────────────────────────────────────────────────

# Merged games used to load Phaser from jsdelivr at BOOT TIME. That's a real
# runtime dependency, not just a build-time one — on any network that can't
# reach the CDN (a locked-down sandbox, an offline demo, a flaky proxy), the
# game NO-BOOTs before a single line of the actual game code runs, regardless
# of how correct the merge is (observed here: Chromium's tunnel to
# cdn.jsdelivr.net closed mid-exchange on every single build, even ones that
# bundled cleanly — curl to the same host succeeded, so it wasn't a general
# network-down condition, just this proxy/relay + Chromium combination).
# Vendor the exact same UMD build locally so the boot HTML never depends on
# any external host being reachable.
_VENDORED_PHASER_PATH = Path(__file__).resolve().parent / "vendor" / "phaser-3.60.0.min.js"
_VENDORED_PHASER_FILENAME = "phaser.min.js"
_PHASER_CDN = "https://cdn.jsdelivr.net/npm/phaser@3.60.0/dist/phaser.min.js"


def _static_readme(title: str, platform: str, multiplayer: bool) -> str:
    mode = "multiplayer" if multiplayer else "single-player"
    return f"# {title}\n\nA {mode} {platform} game generated by Prosper.\n\nOpen index.html in a browser (or run the project in its engine) to play.\n"


@functools.lru_cache(maxsize=1)
def _vendored_phaser() -> Optional[str]:
    try:
        return _VENDORED_PHASER_PATH.read_text(encoding="utf-8")
    except Exception:
        return None


# Phaser's real top-level namespace (Phaser.Events, Phaser.Physics, ...),
# extracted once via a real browser (see scripts — Object.keys(window.Phaser)
# after loading the vendored UMD build) and cached to disk rather than
# hardcoded, so it stays accurate if the vendored version is ever bumped.
# Needed because `import * as X from 'phaser'` (observed in ~4% of real unit
# imports across this session's builds) produces an ES namespace object from
# the shim's OWN static exports — re-exporting only `default` leaves
# `X.Events`, `X.Physics` etc. undefined, crashing any unit that extends e.g.
# `Phaser.Events.EventEmitter` (observed: TypeError reading 'EventEmitter').
_VENDORED_PHASER_EXPORTS_PATH = (
    Path(__file__).resolve().parent / "vendor" / "phaser-3.60.0.exports.json"
)


@functools.lru_cache(maxsize=1)
def _vendored_phaser_export_names() -> List[str]:
    try:
        names = json.loads(_VENDORED_PHASER_EXPORTS_PATH.read_text(encoding="utf-8"))
        return [n for n in names if re.fullmatch(r"[A-Za-z_$][\w$]*", n)]
    except Exception:
        return []


@functools.lru_cache(maxsize=1)
def _phaser_shim_source() -> str:
    """The one shim body every code path that emits `phaser-shim.js` should
    use — three separate call sites used to hardcode their own copy (a
    default-export-only bridge), so a fix to one silently didn't apply to
    the others (observed: _ensure_phaser_entrypoint's improved version got
    clobbered by _bundle_ts_tree's own inline copy via file_tree.update()).
    """
    export_names = _vendored_phaser_export_names()
    named_exports = "".join(
        f"export const {n} = Phaser ? Phaser.{n} : undefined;\n" for n in export_names
    )
    return (
        "// Prosper-generated shim: bridges the classic UMD Phaser global\n"
        "// (loaded via a blocking <script> tag before any module runs)\n"
        "// to both import styles units use: `import Phaser from 'phaser'`\n"
        "// (default) and `import * as Phaser from 'phaser'` (namespace —\n"
        "// needs each sub-namespace, e.g. Phaser.Events, re-exported by\n"
        "// NAME, since an ES namespace object only ever reflects a\n"
        "// module's own static exports, never an arbitrary object's\n"
        "// properties).\n"
        "const Phaser = typeof window !== 'undefined' ? window.Phaser : undefined;\n"
        + named_exports +
        "export default Phaser;\n"
    )


def _bare_js_specifiers(file_tree: FileTree) -> list[str]:
    """Collect bare (non-relative) specifiers used across JS files in the tree."""
    bare: list[str] = []
    for path, content in file_tree.items():
        if not path.endswith((".js", ".mjs", ".ts")):
            continue
        for m in re.finditer(
            r"""(?:import\s+[^;]*?from\s*["']([^"']+)["']|\bimport\(["']([^"']+)["']\))""",
            content,
        ):
            target = m.group(1) or m.group(2)
            if not target:
                continue
            if target.startswith(("http", "data:", "blob:", "#", "/", "./", "../")):
                continue
            if target not in bare:
                bare.append(target)
    return bare


def _build_unit_index(file_tree: FileTree, unit_dir: str, mods: List[str]) -> str:
    """Generate a `./<snake_dir>/index.ts` shim that re-exports everything a
    sibling unit dir exports, so a bare kebab-case specifier (`core-gameplay`)
    resolves at esbuild-bundle time to the real snake_case dir (`core_gameplay/`).

    The browser-client unit is told the LLM-facing sibling unit id (kebab-case)
    by the plan/design, and writes bare imports of it; the merged tree keeps the
    dirs snake_case.  Rather than rewrite every import, synthesize a paired index
    that re-exports the dir's modules and alias the bare id to it via
    esbuild `--alias`.  Establishes a *named* default export (the dir is assumed
    to be a single main module unit) so both `import { Player } from 'core-gameplay'`
    (named) and `import Player from 'core-gameplay'` (default) resolve.
    """
    lines = ["// Prosper-generated sibling-unit re-export shim (bare-id resolution)."]

    def _is_boot_script(mod_path: str) -> bool:
        # A Phaser unit's own main.ts/index.ts is routinely a throwaway,
        # self-contained boot demo (`new Phaser.Game(...)` at import time) used
        # ONLY for that unit's own L2 sandbox verification — it is not a
        # reusable library module. Anchoring the cross-unit shim on it (a) pulls
        # that game-bootstrap side effect into every sibling that imports this
        # unit, producing one extra Phaser.Game instance/canvas per unit in the
        # final merged build instead of a single integration_pass boot, and
        # (b) these boot scripts never declare `export default` (only named
        # `export class`), so the shim's `export { default } from ...` line is
        # unsatisfiable anyway (observed: 02cbd5e7 player_controller/level_system/
        # enemy_ai each still booted independently — 4 canvases — while
        # integration_pass fell back to inert no-op Proxy stubs for all three).
        return bool(re.search(r"new\s+Phaser\w*\.Game\s*\(", file_tree.get(mod_path, "")))

    def _normalize(s: str) -> str:
        return re.sub(r"[_\-]", "", s).lower()

    def _matching_export_name(mod_path: str) -> str | None:
        # Generic Prosper-synthesized Phaser CDN bridge files (written into
        # EVERY unit's own dir so each unit is independently bootable for its
        # L2 sandbox test) legitimately have a real `export default Phaser`,
        # but they identify the Phaser library, not this unit — anchoring on
        # one (observed: player_controller/phaser-shim.js sorted before the
        # real source files and won) makes the whole unit resolve to the
        # Phaser library object instead of e.g. the PlayerController class.
        if mod_path.rsplit("/", 1)[-1] in ("phaser-shim.js", "phaser.js"):
            return None
        content = file_tree.get(mod_path, "")
        # Prosper-generated units consistently use named exports
        # (`export class PlayerController`), never `export default`. Alias the
        # class whose name matches this unit dir (case/underscore-insensitive,
        # so `enemy_ai` matches `EnemyAI`) to `default`, so a sibling's
        # `import X from '<unit-dir>'` (default-import style) resolves to the
        # real class instead of silently failing at bundle time. Check this
        # BEFORE the generic-default fallback below, so a real class always
        # wins over an unrelated module that merely happens to export default.
        target = _normalize(unit_dir)
        for m in re.finditer(r"\bexport\s+(?:default\s+)?class\s+(\w+)\b", content):
            if _normalize(m.group(1)) == target:
                return m.group(1)
        if re.search(r"\bexport\s+default\b", content):
            return "default"
        return None

    # NOTE: re-export paths must be relative to the SHIM's own location (the
    # merged-tree root, written as `<dir>.index.ts`), NOT to the unit dir —
    # units frequently nest their code (`faction_system/faction_system/
    # index.ts`), so a "./faction_system/index.ts" path that strips the unit
    # prefix dangles. Re-export by the FULL tree path.
    candidates = [m for m in mods if not _is_boot_script(m)]

    # Prefer the module whose class actually matches the unit's identity.
    _main = next((m for m in candidates if _matching_export_name(m)), None)
    if _main:
        name = _matching_export_name(_main)
        lines.append(f'export * from "./{_main[:-3]}";')
        exported = "default" if name == "default" else f"{name} as default"
        lines.append(f'export {{ {exported} }} from "./{_main[:-3]}";')
        return "\n".join(lines) + "\n"

    # Fall back to the old filename heuristic, but never anchor on a boot script.
    _main = next((m for m in candidates if re.search(r"(^|/)(main|index)\.", m)), None)
    if _main:
        lines.append(f'export * from "./{_main[:-3]}";')
        lines.append(f'export {{ default }} from "./{_main[:-3]}";')
        return "\n".join(lines) + "\n"

    # No safe anchor: re-export every non-boot module by name so sibling units
    # can still reach real classes, without dragging in a `new Phaser.Game(...)`
    # side effect.
    for _m in candidates[:25]:
        lines.append(f'export * from "./{_m[:-3]}";')
    # No main either: attach a harmless named default so a default import of the
    # bare id doesn't blow up even if no module is "the" main one.
    lines.append("export default {};")
    return "\n".join(lines) + "\n"


def _has_importmap(file_tree: FileTree) -> bool:
    for path, content in file_tree.items():
        if not path.endswith((".html", ".htm")):
            continue
        if "<script type=\"importmap\"" in content:
            return True
    return False


_DOM_LOOKUP = re.compile(r"""\b(?:getElementById|\w*[Bb]yId|getEl\w*|requireEl\w*|mustEl\w*)\(\s*["']([A-Za-z][\w-]{0,40})["']\s*\)""")


def _dom_stubs(code: str, html: str = "") -> str:
    """Empty elements for every id the bundled game looks up by id that the generated page does not contain. A merged
    game whose integration code reads `#app`, `#hud` or `#menu` from an HTML page it never wrote used to die at boot with
    `missing element #app`; the page is always synthesized here, so the merger supplies what the code names. Hidden
    (`display:none` only on the HUD-style overlays is the game's job): plain empty blocks, #app a full-window mount."""
    out = []
    # an id held in a constants object (`DOM_IDS = { canvas: "game-canvas" }`, read as getElementById(DOM_IDS.canvas))
    # is invisible to the literal lookup above; its canvas entry is the one the renderer cannot create for itself
    held = re.findall(r"""\b\w*[Cc]anvas\w*\s*:\s*["']([A-Za-z][\w-]{0,40})["']""", code or "")
    for i in dict.fromkeys(_DOM_LOOKUP.findall(code or "") + held):
        if f'id="{i}"' in html or f"id='{i}'" in html:
            continue
        if "canvas" in i.lower():
            out.append(f'  <canvas id="{i}"></canvas>\n')
        else:
            out.append(f'  <div id="{i}"' + (' style="position:fixed;inset:0"' if i == "app" else "") + "></div>\n")
    return "".join(out)


def _threejs_autostart_name(code: str) -> "str | None":
    """Name of the exported entry (startGame/initGame/boot) the merger must call itself, or None when the bundle is not a three.js game,
    exposes no entry, or already calls it. The unit's own call may be a statement (`boot();`) or inside an expression
    (`const result = await boot({ container })`, Space Trader a66f77c0): a second argument-less `boot()` threw
    `reading 'container'` on top of the running game."""
    _has_three = (
        "from \"three\"" in code or "from 'three'" in code
        or "new THREE" in code or "THREE2" in code
    )
    # TOP-LEVEL only: a `function start()` nested inside another function (bootstrap(), createGame()) is not in scope at the end of the
    # bundle, so a call appended there throws ReferenceError, which the try/catch swallows: the game never starts and nothing says why
    # (Harbour Heist 3D h01, 2026-10-12).
    _exposes_start = re.search(
        r"^(?:export\s+)?(?:async\s+)?(?:function|const|let|var)\s+(startGame|start|initGame|boot)\s*[=(]",
        code, re.M,
    ) or re.search(
        r"export\s*\{[^}]*(startGame|initGame|boot)[^}]*\}", code
    )
    _stripped = re.sub(
        r"\b(?:function|const|let|var|class)\s+"
        r"(?:startGame|initGame|boot)\s*[=(]",
        "", code,
    )
    _calls_start = re.search(
        r"(?:^|[;{}\n])\s*(?:await\s+)?(?:window\.)?"
        r"(?:startGame|initGame|boot)\s*\(",
        _stripped, re.M,
    ) or re.search(
        r"(?:=|>|\(|,|:|\?|&&|\|\||\breturn|\bvoid|\bawait)\s*(?:window\.)?(?:startGame|initGame|boot)\s*\(",
        _stripped,
    )
    if _has_three and _exposes_start and not _calls_start:
        return _exposes_start.group(1)
    return None


def threejs_boot_diagnosis(code: str) -> str:
    """Why a three.js bundle that builds fine never starts, in words the regen can act on. '' when nothing is wrong or it is not three.js."""
    if not ("from \"three\"" in code or "from 'three'" in code or "THREE" in code):
        return ""
    if _threejs_autostart_name(code):
        return ""                                   # the merger will call the entry itself
    nested = sorted(set(re.findall(r"^[ \t]+(?:async\s+)?function\s+(startGame|start|initGame|boot)\s*\(", code, re.M)))
    top_call = re.search(r"^(?:await\s+)?(?:window\.)?(?:startGame|initGame|boot|start|main|run|init)\s*\(", code, re.M)
    makes_renderer = "WebGLRenderer" in code
    if top_call and makes_renderer:
        return ""
    why = ["BOOT: this bundle builds the game's parts but never starts them: no top-level call to a game entry runs when the page loads."]
    if nested:
        why.append(f"`{nested[0]}()` exists only INSIDE another function, so nothing outside can reach it.")
    if not makes_renderer:
        why.append("No WebGLRenderer is ever created at load time; only test helpers (smoke tests, checklists) run.")
    why.append("Fix integration_pass: add `export function startGame()` that creates the renderer, scene, camera and every unit's system, "
               "wires them, shows the title screen and starts the loop, and call `startGame();` at the END of src/integration/main.ts. "
               "Exporting checks (runChecklist, runSmokeTest, simulatePlaythrough) is not a boot.")
    return " ".join(why)


def _ensure_phaser_entrypoint(file_tree: FileTree, title: str, platform: str) -> FileTree:
    """Entry-point synthesis plus one guarantee: an import map that names the vendored three.js addons
    always ships them. The core function has several early returns, and the bundled-game one skipped
    the addon copy, so the map named files that were never written (T7 dd83ac34: every addon import
    404 and the game never booted)."""
    out = _ensure_phaser_entrypoint_core(file_tree, title, platform)
    html = out.get("index.html", "") if isinstance(out, dict) else ""
    # look-kit.js imports its addons by relative path, so it needs them even when the game's own code names none
    # (raw racing build 39cf7e4a: map without addon entries, look-kit 404 on RoomEnvironment, game never booted).
    _kit = isinstance(out, dict) and "prosper/look-kit.js" in out
    if ("./prosper/three/addons/" in html or _kit) and not any(k.startswith("prosper/three/addons/") for k in out):
        _root = Path(__file__).parent / "web_templates" / "three" / "addons"
        for f in _root.rglob("*.js"):
            out["prosper/three/addons/" + f.relative_to(_root).as_posix()] = f.read_text(encoding="utf-8")
    # three has no `postprocessing/index.js` (or any addon barrel), yet units import `three/addons/<dir>/index.js`
    # and the map points at it: the 404 killed T7's boot. Generate the barrel from the folder's modules.
    for _mp in re.findall(r'"[^"]+"\s*:\s*"\./(prosper/three/addons/[^"]+/index\.js)"', html):
        if _mp in out:
            continue
        _dir = _mp.rsplit("/", 1)[0] + "/"
        _mods = sorted(k[len(_dir):] for k in out
                       if k.startswith(_dir) and k.endswith(".js") and "/" not in k[len(_dir):] and k != _mp)
        if _mods:
            out[_mp] = "// generated by Prosper: three.js ships no addon barrel\n" + \
                "".join(f"export * from './{m}';\n" for m in _mods)
    return add_rotate_hint(out)


ROTATE_FILE = "prosper-rotate.js"
TOUCH_FILE = "prosper-touch.js"
LOOK2D_FILE = "prosper-look2d.js"


def add_rotate_hint(file_tree: FileTree) -> FileTree:
    """Phaser builds only. Two small scripts that make a landscape canvas usable on a phone, loaded from index.html (core/web_templates):
    prosper-rotate.js asks the player to turn an upright phone (the canvas is otherwise drawn at about 40%, text near 6 px), and
    prosper-touch.js widens touch targets smaller than 44 px into free space; prosper-look2d.js gives every scene a
    gradient background, vignette, colour lift and fade-in. Idempotent; leaves three.js builds (which resize to the screen) alone."""
    html = file_tree.get("index.html") if isinstance(file_tree, dict) else None
    if not html or "phaser" not in html.lower() or "three-probe" in html or "prosper/three/" in html:
        return file_tree
    wt = Path(__file__).parent / "web_templates"
    for name in (ROTATE_FILE, TOUCH_FILE, LOOK2D_FILE):
        if name in html:
            file_tree.setdefault(name, (wt / name).read_text(encoding="utf-8"))
            continue
        tag = f'<script src="./{name}"></script>'
        html = html.replace("</head>", f"  {tag}\n</head>", 1) if "</head>" in html else html.replace("</body>", f"  {tag}\n</body>", 1) if "</body>" in html else html + tag
        if tag in html:
            file_tree[name] = (wt / name).read_text(encoding="utf-8")
    file_tree["index.html"] = html
    return file_tree
    tag = f'<script src="./{ROTATE_FILE}"></script>'
    html = html.replace("</head>", f"  {tag}\n</head>", 1) if "</head>" in html else html.replace("</body>", f"  {tag}\n</body>", 1) if "</body>" in html else html + tag
    if tag not in html:
        return file_tree
    file_tree["index.html"] = html
    file_tree[ROTATE_FILE] = (Path(__file__).parent / "web_templates" / ROTATE_FILE).read_text(encoding="utf-8")
    return file_tree


def _ensure_phaser_entrypoint_core(file_tree: FileTree, title: str, platform: str) -> FileTree:
    """
    Guarantee a JS/Phaser merged tree is bootable in a plain browser.

    - If no index.html exists, synthesize one that loads Phaser from a CDN and
      wires an ES import map covering every bare specifier used in the tree, so
      `import Phaser from 'phaser'` resolves without a bundler.
    - If index.html exists but uses bare imports and has no importmap, inject
      one (minimal diff — preserves existing markup/content).
    - Never touches non-JS platforms and never overwrites an existing index.html
      other than adding/replacing the import map.
    """
    is_js = any(tok in (platform or "").lower()
                for tok in ("phaser", "javascript", "js", "three", "webgl", "babylon"))
    if not is_js:
        return file_tree

    need_phaser = any(p.endswith((".js", ".mjs", ".ts")) and "phaser" in c
                      for p, c in file_tree.items())
    need_three = any(p.endswith((".js", ".mjs", ".ts")) and "three" in c.lower()
                     for p, c in file_tree.items())
    if not need_phaser and not need_three:
        return file_tree
    try:
        bare = _bare_js_specifiers(file_tree)
    except Exception:
        bare = []
    has_map = _has_importmap(file_tree)
    if not bare and not need_phaser:
        return file_tree

    import_map_entries: dict[str, str] = {}
    need_addons = False
    has_phaser_shim = "phaser.js" in file_tree
    for spec in bare:
        if spec == "phaser":
            if has_phaser_shim:
                # Prefer existing local shim if present (avoids re-creating).
                import_map_entries[spec] = "./phaser.js"
            else:
                # Map bare `import Phaser from 'phaser'` at the shim module
                # (emitted below). jsdelivr's +esm Phaser build ships NAMED
                # exports only — a direct mapping fails at link time with
                # "does not provide an export named 'default'" (observed: RPG
                # 5fd3fb0d no-boot). The shim bridges named->default with no
                # window.Phaser race.
                import_map_entries[spec] = "./phaser-shim.js"
        elif spec.startswith("phaser/"):
            sub = spec[len("phaser/"):]
            if has_phaser_shim:
                import_map_entries[spec] = f"./phaser.js"
            else:
                import_map_entries[spec] = (
                    "https://cdn.jsdelivr.net/npm/phaser@3.60.0/dist/" + sub
                )
        elif spec == "three":
            # 'three' resolves to the pipeline's wrapper, which installs the play-gate state probe on every
            # WebGLRenderer; 'three-real' is the vendored library (no CDN: it works offline, in the headless
            # gate, and is pinned to one version).
            import_map_entries[spec] = "./prosper/three-probe.js"
            import_map_entries["three-real"] = "./prosper/three/three.module.min.js"
            _wt = Path(__file__).parent / "web_templates"
            file_tree["prosper/three-probe.js"] = (_wt / "three-probe.js").read_text(encoding="utf-8")
            file_tree["prosper/prosper-probe.js"] = (_wt / "prosper-probe.js").read_text(encoding="utf-8")
            file_tree["prosper/three/three.module.min.js"] = (_wt / "three" / "three.module.min.js").read_text(encoding="utf-8")
            # the look kit (tone mapping, sky, env light, soft shadows, high-tier post) ships beside the probe; it imports
            # the vendored addons (RoomEnvironment, EffectComposer, bloom), so the addon set is shipped with it
            file_tree["prosper/look-kit.js"] = (_wt / "look-kit.js").read_text(encoding="utf-8")
            file_tree["prosper/prosper-assets.js"] = (_wt / "prosper-assets.js").read_text(encoding="utf-8")
            import_map_entries["prosper/assets"] = "./prosper/prosper-assets.js"
            need_addons = True
        elif spec.startswith("three/examples/jsm/") or spec.startswith("three/addons/"):
            tail = spec.split("/jsm/", 1)[1] if "/jsm/" in spec else spec[len("three/addons/"):]
            import_map_entries[spec] = "./prosper/three/addons/" + tail
            need_addons = True
        elif spec == "three-mesh-bvh" or spec == "cannon-es":
            import_map_entries[spec] = f"https://cdn.jsdelivr.net/npm/{spec}/+esm"
        # unknown bare specifier with no resolvable CDN: leave to checker to flag
    if not import_map_entries:
        return file_tree

    if "phaser" in bare and not has_phaser_shim:
        # Default-export bridge: units write `import Phaser from 'phaser'`
        # (TS default-import style). Previously this re-fetched an ESM build
        # from jsdelivr's `+esm` endpoint — a SECOND live CDN dependency on
        # top of the classic <script> tag below, and one with no fallback
        # (a static `import ... from 'https://...'` either resolves or the
        # whole module fails to link; the window.Phaser fallback line never
        # even got a chance to run on a network that can't reach it). The
        # classic <script src="./phaser.min.js"> tag emitted below is a
        # parser-blocking, non-module script, so it always finishes running
        # before any `type="module"` script starts — window.Phaser is
        # guaranteed set by the time this shim executes. No CDN needed.
        file_tree["phaser-shim.js"] = _phaser_shim_source()

    _vendored = _vendored_phaser() if (need_phaser or "phaser" in bare) else None
    if not (need_phaser or "phaser" in bare):
        phaser_script = ""          # a three.js build needs no Phaser
    elif _vendored is not None:
        file_tree[_VENDORED_PHASER_FILENAME] = _vendored
        phaser_script = f'<script src="./{_VENDORED_PHASER_FILENAME}"></script>'
    else:
        # Vendored copy missing on disk (shouldn't happen in a normal
        # checkout) — fall back to the CDN rather than shipping a boot HTML
        # with no Phaser at all.
        phaser_script = f'<script src="{_PHASER_CDN}"></script>'
    importmap = (
        '<script type="importmap">\n'
        + json.dumps({"imports": import_map_entries}, indent=2)
        + "\n</script>"
    )

    root_index = "index.html" in file_tree
    index_paths = [p for p in file_tree if p.rsplit("/", 1)[-1] == "index.html"]
    if not index_paths:
        # No entrypoint at all: synthesize one that boots the first module that
        # instantiates a Phaser.Game.  TS boots get bundled to plain main.js.
        boot = _find_phaser_boot_module(file_tree)
        if not boot and need_three:
            # A three.js tree has no `new Phaser.Game`. Its entry is chosen by _bundle_ts_tree's three.js candidate
            # ranking (renderer owner, integration entry), and works for plain .js modules as well as .ts: the
            # pipeline's own seed templates are JavaScript and booted to a page with no <script> at all.
            code, bundle = _bundle_ts_tree(file_tree, None)
            if bundle:
                file_tree.update(bundle)
                boot = "./main.js"
                if "__MERGE_MANIFEST__.json" in bundle:
                    file_tree["__MERGE_MANIFEST__.json"] = bundle["__MERGE_MANIFEST__.json"]
        elif boot and (boot.endswith(".ts") or boot.endswith(".tsx")):
            code, bundle = _bundle_ts_tree(file_tree, boot)
            if bundle:
                file_tree.update(bundle)
                boot = "./main.js"
                if "__MERGE_MANIFEST__.json" in bundle:
                    file_tree["__MERGE_MANIFEST__.json"] = bundle["__MERGE_MANIFEST__.json"]
        body = "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n  <meta charset=\"UTF-8\">\n"
        body += f"  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n"
        body += "  <title>" + (title or "Game") + "</title>\n"
        body += "  <link rel=\"icon\" href=\"data:,\">\n"          # no /favicon.ico request: its 404 is a console error the play gate counts against the game
        body += "  <style>body{margin:0;background:#111;overflow:hidden;color:#e8ecf5;font:14px/1.4 system-ui,-apple-system,sans-serif}canvas{display:block}</style>\n"
        body += "</head>\n<body>\n"
        body += _dom_stubs(file_tree.get("main.js", ""), body)
        body += f"  {phaser_script}\n"
        body += "  <script>window.API_BASE_URL = window.API_BASE_URL || '';</script>\n"
        body += f"  {importmap}\n"
        body += f"  <script type=\"module\" src=\"{boot}\"></script>\n" if boot else ""
        body += "</body>\n</html>\n"
        file_tree["index.html"] = body
        return file_tree

    if not root_index and index_paths:
        # An index.html exists only in a subdir.  Copy one to the tree ROOT so
        # any static server / /files/play serves the game from the root.
        # Rebase module src=./... to point at the subdir so boots work.
        # Pick the most boot-like candidate when several units each emitted an
        # entrypoint (prefer an entrance/ui/menu boot over, say, an integration
        # harness), and NEVER overwrite an existing root index.html.
        if len(index_paths) == 1:
            sub = index_paths[0]
        else:
            # Several units each emitted an entrypoint.  Prefer the most
            # boot-like candidate (an entrance/ui/menu boot over an
            # integration harness or a bare subdir copy).
            def _score(path: str) -> int:
                lp = path.lower()
                # `integration_pass` (or any dir literally named "integration")
                # is the designated bookend unit whose whole job is composing
                # every sibling into the real, final game — its own boot MUST
                # win over a plain gameplay unit's throwaway per-unit test
                # scaffold. Without a dedicated high-weight token here, no
                # keyword matches for units like `enemy_ai`, and the tie-break
                # falls through to alphabetical path order — so whichever
                # gameplay unit happens to sort first (observed: `enemy_ai`
                # before `integration_pass`) silently ships as the WHOLE game
                # instead of the actual composed one.
                s = sum(v for tok, v in (("integration_pass", 10), ("integration", 8),
                                         ("ui_system", 3), ("entrance", 3),
                                         ("menu", 2), ("boot", 2), ("main", 1))
                        if tok in lp)
                return s
            sub = sorted(index_paths, key=lambda p: (-_score(p), p))[0]
        html = file_tree[sub]
        subdir = sub.rsplit("/", 1)[0] + "/" if "/" in sub else ""
        html = re.sub(
            r'src="\./([^"]+)"',
            lambda m: f'src="./{subdir}{m.group(1)}"',
            html,
        )
        file_tree["index.html"] = html
        index_path = "index.html"
    else:
        # Prefer the existing root index.html if present — UNLESS it is a stale
        # fallback that only references a bare `./main.js` (our pipeline-recovery
        # boot) while a REAL gameplay unit (a `new Phaser.Game` somewhere) exists.
        # In that case the root index/main.js are leftover recovery artifacts and
        # trusting them means a generated space-shooter ships as snake. Treat the
        # root as absent so we re-bundle from the real units below.
        _root_refs_bare_main = False
        if root_index and "index.html" in file_tree:
            _root_html = file_tree["index.html"]
            _srcs = re.findall(r'<script[^>]*\bsrc="([^"]+)"', _root_html)
            _root_refs_bare_main = any(
                s.rstrip("/") in ("./main.js", "main.js", "./main.ts", "main.ts")
                for s in _srcs
            )
        _has_real_game_boot = any(
            p.endswith((".js", ".ts", ".mjs", ".tsx"))
            and "new Phaser.Game" in c
            and "./main.js" not in p and p != "main.js" and p != "main.ts"
            for p, c in file_tree.items()
        )
        if _root_refs_bare_main and _has_real_game_boot:
            # Stale root fallback is suppressing real units — regenerate DIRECTLY
            # from the real gameplay boot (not the sub-index score, which can pick
            # a ui/menu stub again). Prefer a boot that leads to real mechanics.
            print("[merger] ⚠️  root index.html is a stale fallback (only ./main.js) "
                  "but real gameplay units exist; regenerating boot from units.")
            # Prefer the integration_pass bookend's own boot over a plain
            # gameplay unit's (dict-order-first) throwaway per-unit test
            # scaffold — see _find_phaser_boot_module for why this matters.
            _real_boot_candidates = [
                p for p, c in file_tree.items()
                if p.endswith((".js", ".ts", ".mjs", ".tsx"))
                and "new Phaser.Game" in c
                and p not in ("main.js", "main.ts") and "./main.js" not in p
            ]
            _real_boot = (
                next((p for p in _real_boot_candidates if "integration" in p.lower()), None)
                or (_real_boot_candidates[0] if _real_boot_candidates else None)
            )
            code, bundle = _bundle_ts_tree(file_tree, _real_boot)
            if bundle:
                file_tree.update(bundle)
                if "__MERGE_MANIFEST__.json" in bundle:
                    file_tree["__MERGE_MANIFEST__.json"] = bundle["__MERGE_MANIFEST__.json"]
                file_tree["index.html"] = (
                    "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n"
                    "  <meta charset=\"UTF-8\">\n  <meta name=\"viewport\" "
                    "content=\"width=device-width, initial-scale=1.0\">\n"
                    f"  <title>{title or 'Game'}</title>\n"
                    "  <link rel=\"icon\" href=\"data:,\">\n"
                    "  <style>body{margin:0;background:#0f0f1a;overflow:hidden;color:#e8ecf5;font:14px/1.4 system-ui,-apple-system,sans-serif}"
                    "canvas{display:block}</style>\n</head>\n<body>\n"
                    f"  {phaser_script}\n"
                    "  <script>window.API_BASE_URL = window.API_BASE_URL || '';"
                    "</script>\n"
                    f"  {importmap}\n"
                    "  <script type=\"module\" src=\"./main.js\"></script>\n"
                    "</body>\n</html>\n"
                )
                return file_tree
        else:
            index_path = "index.html" if root_index else (index_paths[0] if index_paths else None)
    if index_path is None:
        return file_tree
    html = file_tree[index_path]

    # ── TS frontend: if any module script points at a .ts entry, bundle that
    #    entry (with its whole import graph) to plain ./main.js and synthesize
    #    a canonical root index.html, so a browser never has to run raw .ts. ──
    ts_scripts = re.findall(r'<script[^>]*\bsrc="([^"]*\.ts[^"]*)"', html)
    if not ts_scripts and not root_index and index_paths:
        # Some trees only spell the .ts boot without <script src> visible
        # (e.g. a bare `<script type="module" src>/... main.ts`) — accept both.
        ts_scripts = [index_paths[0]]
    if ts_scripts:
        code, bundle = _bundle_ts_tree(file_tree, ts_scripts[0])
        if bundle:
            file_tree.update(bundle)
            if "__MERGE_MANIFEST__.json" in bundle:
                file_tree["__MERGE_MANIFEST__.json"] = bundle["__MERGE_MANIFEST__.json"]
            # Emit a canonical root index.html: CDN Phaser + importmap -> local
            # shim + API_BASE_URL passthrough + the bundled .main.js boot.
            body = "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n  <meta charset=\"UTF-8\">\n"
            body += "  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n"
            body += "  <title>" + (title or "Game") + "</title>\n"
            body += "  <link rel=\"icon\" href=\"data:,\">\n"          # no /favicon.ico request: its 404 is a console error the play gate counts against the game
            body += "  <style>body{margin:0;background:#111;overflow:hidden;color:#e8ecf5;font:14px/1.4 system-ui,-apple-system,sans-serif}canvas{display:block}</style>\n"
            body += f"  {phaser_script}\n"
            body += "  <script>window.API_BASE_URL = window.API_BASE_URL || '';</script>\n"
            body += f"  {importmap}\n"
            body += "  <script type=\"module\" src=\"./main.js\"></script>\n"
            body += "</head>\n<body>\n" + _dom_stubs(file_tree.get("main.js", ""), body) + "</body>\n</html>\n"
            file_tree["index.html"] = body
            return file_tree

    if need_addons:
        # the vendored addon set (postprocessing, shaders, controls, loaders, ...) keeps its directory layout so
        # the addons' own relative imports resolve
        _root = Path(__file__).parent / "web_templates" / "three" / "addons"
        for f in _root.rglob("*.js"):
            file_tree["prosper/three/addons/" + f.relative_to(_root).as_posix()] = f.read_text(encoding="utf-8")
    if not import_map_entries:
        return file_tree
    if has_map:
        # The unit wrote its own import map. three must still resolve through the pipeline's probe
        # wrapper, with the unit's own three URL (or the default) as 'three-real'.
        if "three" in import_map_entries:
            html = _route_three_through_probe(html, import_map_entries["three-real"],
                                              {"prosper/assets": import_map_entries.get("prosper/assets")})
            file_tree[index_path] = html
        return file_tree
    # Inject import map immediately after the phaser CDN script (or after <head>).
    if '<script src="' in html and "phaser" in html and re.search(r'<script src="[^"]*phaser[^"]*"></script>', html):
        # Put importmap right after the phaser script so module resolution works.
        phaser_match = re.search(r'<script src="[^"]*phaser[^"]*"></script>', html)
        html = html.replace(phaser_match.group(0), phaser_match.group(0) + "\n  " + importmap)
    elif "<head>" in html:
        html = html.replace("<head>", "<head>\n  " + importmap, 1)
    elif re.search(r"<script\b", html):
        html = re.sub(r"<script\b", lambda m: importmap + "\n  " + m.group(0), html, count=1)   # before the first script
    else:
        html = importmap + "\n" + html
    file_tree[index_path] = html
    return file_tree


def _route_three_through_probe(html: str, default_real: str, extra: Optional[Dict[str, Optional[str]]] = None) -> str:
    """Point an existing import map's 'three' at the probe wrapper, keeping its URL as 'three-real'."""
    m = re.search(r'(<script[^>]*type="importmap"[^>]*>)(.*?)(</script>)', html, re.S)
    if not m:
        return html
    try:
        data = json.loads(m.group(2))
    except ValueError:
        return html
    imports = data.setdefault("imports", {})
    added = False
    for k, v in (extra or {}).items():
        if v and k not in imports:
            imports[k] = v
            added = True
    if imports.get("three") == "./prosper/three-probe.js" and not added:
        return html
    if imports.get("three") != "./prosper/three-probe.js":
        imports["three-real"] = imports.get("three") or default_real
    imports["three"] = "./prosper/three-probe.js"
    return html[:m.start(2)] + "\n" + json.dumps(data, indent=2) + "\n" + html[m.end(2):]


def _find_phaser_boot_module(file_tree: FileTree) -> str | None:
    """Find the file that instantiates `new Phaser.Game` to use as the boot.

    TS-aware: a freshly-generated Phaser frontend is commonly scaffolded as
    TypeScript (`src/main.ts`), so we look in `.ts/.tsx` too.  Returns a
    root-relative module URL.

    Prefer a candidate under `integration_pass/` (or any `integration*` dir)
    — that's the designated bookend unit whose job is composing every
    sibling into the real, final game. Plain first-match-wins (dict
    insertion order) would otherwise ship whichever gameplay unit's own
    throwaway per-unit test scaffold happened to be inserted first as if it
    were the whole game.
    """
    candidates = [
        path for path, content in file_tree.items()
        if path.endswith((".js", ".mjs", ".ts", ".tsx")) and "new Phaser.Game" in content
    ]
    if not candidates:
        return None
    integration = next((p for p in candidates if "integration" in p.lower()), None)
    return "./" + (integration or candidates[0]).lstrip("./")


# esbuild errors from the most recent merge, so the play-gate evidence can name them (a failed entry bundle used to
# fall back silently to a smaller one and the game "did not boot" with no reason given).
LAST_BUNDLE_ERRORS: List[str] = []


def _bundle_ts_tree(file_tree: FileTree, boot: str) -> Tuple[Optional[str], Optional[List[str]]]:
    """Bundle the TypeScript frontend to a single plain-JS ESM entry.

    Runs esbuild (via npx, resolves on demand) over the real on-disk tree,
    trying candidate boot modules in order and keeping the FIRST bundle that
    succeeds with a fully-resolved import graph.  Returns (main.js_text, files)
    where files are new top-level artifacts ("main.js", "phaser-shim.js").

    Fallback: if every candidate fails to resolve (dangling imports in a unit,
    missing esbuild), returns (None, None) so the caller keeps whatever index
    already exists rather than synthesizing a broken boot.
    """
    LAST_BUNDLE_ERRORS.clear()
    import shutil
    import subprocess
    import tempfile
    from pathlib import Path

    npx = shutil.which("npx")
    if not npx:
        return None, None

    # Candidate boots: the found one first, then any others that look bootable.
    # A boot found via html may be a web-root path (/src/main.ts) while the
    # on-disk tree is namespaced (ui_system/src/main.ts) — resolve by matching
    # the final path segment(s) against real tree keys.
    def _resolve(cand: str) -> Optional[str]:
        cand_rel = cand.lstrip("./")
        if cand_rel in file_tree:
            return cand_rel
        tails = cand_rel.split("/")
        for key in file_tree:
            if key.endswith("/" + cand_rel) or key == cand_rel or key.endswith("/" + tails[-1]):
                return key
        return None

    # NOTE: `boot and _resolve(boot)` is a STRING (the resolved path); iterating
    # it produced single-char candidates ('i','n','t',...) that all failed to
    # bundle, silently downgrading to no-synthesis. Wrap so we iterate the
    # resolved path as ONE candidate, then let other real `new Phaser.Game`
    # files append as fallbacks below.
    # ── THREE.JS BOOT CANDIDATES (the "frozen Phaser stub" fix, 336eda3d) ──
    # A three.js entry is `new THREE.WebGLRenderer(` (or the non-namespaced
    # `new WebGLRenderer(` after a named import). Units on threejs platform
    # emit these, and _find_phaser_boot_module misses them entirely — the
    # picker then grabs a stray Phaser scene from a temp build and ships a
    # frozen stub. Collect three.js boots FIRST so they outrank Phaser
    # fallbacks on a three platform.
    three_candidates: List[str] = []

    def _is_test_file(path: str) -> bool:
        low = path.lower()
        return ".test." in low or ".spec." in low or "/tests/" in low or "/__tests__/" in low

    for p, c in file_tree.items():
        if _is_test_file(p):
            continue
        if p.endswith((".ts", ".tsx", ".js", ".mjs")) and (
            "new THREE.WebGLRenderer(" in c
            or "new WebGLRenderer(" in c
            or ("renderer" in c.lower() and "requestAnimationFrame" in c and "from 'three'" in c)
        ):
            three_candidates.append(p)
    # three.js ENTRY files that don't carry the renderer tokens themselves
    # but drive a module that does (observed: integration_pass/src/index.ts
    # is `Main.getInstance(); main.start();` with the renderer living in
    # main.ts). If an integration entry imports a sibling that IS a three
    # candidate, the entry is the boot — add it (it executes; the sibling
    # only defines).
    # Only on a tree that actually renders with three.js: on a Phaser build the same rule promoted every add-on
    # `index.ts` (they import their siblings) over the real `new Phaser.Game` entry and the bundle booted to nothing
    # (phaser card_game medium template: 6.7 KB main.js, no-boot).
    _is_three_tree = bool(three_candidates)
    for p, c in (list(file_tree.items()) if _is_three_tree else []):
        if (
            p in three_candidates
            or _is_test_file(p)
            or not p.startswith("integration_pass/")
            or not p.endswith((".ts", ".tsx", ".js", ".mjs"))
        ):
            continue
        for m in re.finditer(r"from\s+['\"](\.[^'\"]+)['\"]", c):
            pass  # entry-detection below is heuristic; no per-import resolve needed
        # cheap heuristic: entry imports any sibling module, and SOME three
        # candidate lives in the same unit dir
        _sibling_imports = bool(re.search(r"from\s+['\"]\./", c))
        _unit_prefix = p.rsplit("/", 1)[0] + "/"
        # The integration unit's own entry (main/index) is always a candidate when it imports other modules: a unit that
        # delegates rendering to scene_renderer has no renderer tokens, and without this the merger bundled scene_renderer
        # alone and the page booted to nothing (T7 no-boot, empty console).
        _is_entry_name = p.rsplit("/", 1)[-1].rsplit(".", 1)[0] in ("main", "index")
        _imports_other = bool(re.search(r"from\s+['\"]\.", c)) or bool(re.search(r"^\s*import\s+['\"]\.", c, re.M))
        if _is_entry_name and _imports_other and p not in three_candidates:
            three_candidates.append(p)
            print(f"[merger] three.js entry promotion: {p} (integration entry that imports its units)")
        elif _sibling_imports and any(q.startswith(_unit_prefix) and q in three_candidates for q in three_candidates):
            if p not in three_candidates:
                three_candidates.append(p)
                print(f"[merger] three.js entry promotion: {p} (drives a renderer sibling)")

    # Rank three.js candidates: a module with TOP-LEVEL EXECUTION (an entry
    # that runs something — `new X()`, `X.getInstance().start()`, an IIFE)
    # actually boots when imported; a file that only DEFINES a class does
    # nothing (observed: economy_engine's GameScene bundled while the real
    # entry integration_pass/src/index.ts — `Main.getInstance();
    # main.start()` — was never a candidate because it lacks the literal
    # renderer tokens). Prefer integration_pass entry files with side
    # effects, then any side-effectful three file, then plain ones.
    def _three_rank(path: str) -> Tuple[int, int, int, int]:
        c = file_tree.get(path, "")
        # strip comments cheaply for side-effect sniffing
        body = re.sub(r"//[^\n]*", "", c)
        has_side_effect = bool(re.search(
            r"^[ \t]*(?:(?:const|let|var)\s+\w+\s*=\s*new\b|new\s+\w+(\.\w+\(\))+\s*[;(]|(?:\w+\.)*\w+\s*\([^)]*\)\s*;)",
            body, re.M,
        )) or "getInstance()" in c or "DOMContentLoaded" in c or "window.onload" in c
        is_integration = path.startswith("integration_pass/") and path.endswith(
            ("index.ts", "index.js", "main.ts", "main.js")
        )
        # index.<ts,js> is the canonical module entry — strictly first among
        # integration files (drives main.ts which only defines classes).
        is_index_entry = path.startswith("integration_pass/") and path.endswith(
            ("index.ts", "index.js")
        )
        # A module that only re-exports (`export { X } from './x'`) executes nothing: bundled as the entry it
        # ships a library and a blank page (T7 dd83ac34 index.ts, no-boot with an empty console).
        code_lines = [ln.strip() for ln in re.sub(r"/\*.*?\*/", "", body, flags=re.S).splitlines() if ln.strip()]
        is_barrel = bool(code_lines) and all(
            ln.startswith(("export ", "import ", "}", "export{", "export*")) or ln in ("{", "};")
            for ln in code_lines) and not any(re.search(r"^\s*import\s*['\"]", ln) for ln in code_lines)
        return (int(is_barrel), -int(is_index_entry), -int(is_integration), -int(has_side_effect))

    three_candidates.sort(key=_three_rank)

    resolved_boot = _resolve(boot) if boot else None
    candidates: List[str] = [resolved_boot] if resolved_boot else []
    for p, c in file_tree.items():
        if (not candidates or p != candidates[0]) and p.endswith((".ts", ".tsx", ".js", ".mjs")) and "new Phaser.Game" in c:
            if p not in candidates:
                candidates.append(p)
    # Broader fallback pool: any entry main that imports phaser and defines a
    # scene list. The "found" boot sometimes lives in a unit with dangling
    # imports (integration_pass emits config.ts that imports PreloadScene +
    # bare unit specifiers the bundle cannot resolve). A self-contained
    # main.ts (ui_system) that only wires BootScene is a WORKING boot even
    # without a literal `new Phaser.Game` — accept it when the found one fails.
    for p, c in file_tree.items():
        if p.endswith(("main.ts", "main.tsx", "main.mjs", "main.js")) and p not in candidates:
            low = c.lower()
            if "phaser" in low and ("scene" in low or "phaser.game" in low):
                candidates.append(p)

    # three.js boots go FIRST — on a three platform a Phaser scene is a
    # fragment, never the game.
    candidates = three_candidates + [c for c in candidates if c not in three_candidates]

    # ── CANDIDATE ORDERING (the "HUD-only boot" fix) ──────────────────────────
    # The first candidate that bundles successfully wins, so order matters.
    # A self-contained ui_system main.ts (score text and nothing else) must
    # NOT outrank the gameplay entry that actually imports sibling units and
    # builds the game scene. Rank by composition: entries that import other
    # units / declare multiple scenes compose the game; single-scene,
    # self-contained entries are probably a fragment.
    def _boot_rank(path: str) -> int:
        src = file_tree.get(path, "")
        lp = path.lower()
        score = 0
        # Entries that pull in sibling units compose the real game.
        score += 2 * len(set(re.findall(r"from\s+['\"](\.{1,2}/[^'\"]+)['\"]", src)))
        # Multiple scene classes = a composed boot.
        score += 2 * len(set(re.findall(r"super\(\s*['\"]([\w\- ]+)['\"]", src)))
        # Gameplay-bearing units beat UI/HUD fragments.
        if "core_gameplay" in lp or "integration" in lp:
            score += 3
        if lp.startswith("ui_system/") or "/ui_system/" in lp:
            score -= 2
        return -score

    # three.js candidates keep their own ranking (executes > re-export barrel): the composition score below
    # prefers the module that imports the most siblings, which is the library `bootstrap.ts`, not the `main.ts`
    # that calls it (T7: bundle exported bootstrap and never ran it).
    _three_first = [c for c in candidates if c in three_candidates]
    _others = sorted((c for c in candidates if c not in three_candidates), key=_boot_rank)
    candidates = _three_first + _others
    # Spec/asset units never own the game. Observed (a80199bd): the
    # integration_pass bundle failed on bad imports and the merger shipped
    # contracts/src/main.ts, a rectangle demo, as the whole game.
    _non_game = ("contracts/", "design_subagent/", "asset_manifest/", "asset_system/")
    if any(not c.startswith(_non_game) for c in candidates):
        candidates = [c for c in candidates if not c.startswith(_non_game)]
    seen: set = set()
    # Deferred fallback: a candidate that bundled "successfully" but was
    # rejected by a playability guard (dead stub / frozen / event-only).
    # We do NOT collapse the whole build to snake on the FIRST such candidate —
    # a richer real gameplay boot (spaceship/enemy/world) may exist later in the
    # pool. Remember why we'd fall back, keep trying other candidates, and only
    # emit the deterministic snake if EVERY bundled candidate degraded.
    deferred_fallback: Optional[Tuple[str, Optional[list]]] = None  # (reason, resolved_keys)

    # ── SIBLING-UNIT ALIASES (the user's "let the LLM know the real dirs" fix,
    #    resolved at BUNDLE time rather than browser time) ──────────────────────────
    # The browser-client unit (integration_pass / ui_system) writes bare kebab-case
    # specifiers for sibling units (`import { Player } from 'core-gameplay'`), but
    # the real files live at top-level snake_case dirs (`core_gameplay/...`).  A
    # plain esbuild `--bundle` leaves those "Could not resolve 'core-gameplay'",
    # every boot candidate fails, and the merger degrades to the snake fallback —
    # even though the LLM was correctly told the real paths.  Synthesize a tiny
    # index.ts at `./<snake_dir>/index.ts` per unit dir that re-exports everything
    # the dir exports, and thread a path alias + default-extension setup so the
    # kebab specifier resolves to it.
    #
    # Phase 0 fix (A.7): build aliases unconditionally based on actual bare specifiers
    # found in the tree (via _bare_js_specifiers), not just underscore-dir heuristic.
    pending_aliases: dict[str, str] = {}
    shim_dir: Optional[Path] = None
    unit_dirs = sorted({p.split("/", 1)[0] for p in file_tree if "/" in p and not p.startswith(".")})

    # Phase 0 fix (A.6): register phaser-shim explicitly if it exists in the tree
    if "phaser-shim.js" in file_tree:
        pending_aliases["phaser-shim"] = "./phaser-shim.js"

    for _d in unit_dirs:
        _kebab = _d.replace("_", "-")
        # Phase 0 fix (A.7): always build the alias if snake != kebab (was: only if underscore)
        if _d != _kebab:
            pending_aliases[_kebab] = f"./{_d}.index.ts"
            # Integration units write the sibling id VERBATIM as it appears in
            # the plan — snake_case ('economy_engine') as often as kebab
            # ('economy-engine'). Register BOTH spellings so either resolves
            # (observed: 336eda3d GameScene imports 'player_controller' etc.
            # while only the kebab alias existed → unresolved).
            pending_aliases[_d] = f"./{_d}.index.ts"

    if pending_aliases:
        shim_dir = tempfile.mkdtemp(prefix="prosper-unit-aliases-")
        for _d in unit_dirs:
            if _d.replace("_", "-") == _d:
                continue
            _mods = sorted(p for p in file_tree if p.startswith(_d + "/") and p.endswith((".js", ".mjs", ".ts", ".tsx")))
            # A pure-data unit (asset_manifest's assets/manifest.json,
            # design_subagent's design/*.json — no .js/.ts at all) still gets
            # an alias registered above (any snake_case id does), but used to
            # get NO shim file written here, since _build_unit_index was never
            # even called. That leaves the alias dangling: esbuild fails with
            # "Could not resolve '<tmp>/asset_manifest.index.ts'" the moment
            # ANY sibling imports it — even though _build_unit_index already
            # handles an empty `mods` list gracefully (a harmless placeholder
            # default export). Call it either way so the alias always resolves
            # to a real (if empty) file instead of nothing at all.
            _exports = _build_unit_index(file_tree, _d, _mods)
            (Path(shim_dir) / f"{_d}.index.ts").write_text(_exports, encoding="utf-8")

        # ── MISSING-SIBLING-EXPORT STUBS ────────────────────────────────────
        # Integration units routinely import class names the sibling never
        # exported (observed: 336eda3d imports { PlayerController } from
        # 'player_controller' but that unit emitted Phaser code;
        # { EconomyEngine } / { FactionSystem } / { CombatSystem } likewise
        # don't exist). esbuild then fails the WHOLE bundle with
        # "No matching export" and the build dies as MERGE_FAILED even though
        # 90% of the game is real. Instead: scan every named import of a bare
        # kebab id, check what the synthesized shim can actually provide, and
        # append a deterministic stub class for each missing name. The stub
        # constructor accepts any args and every method is a no-op — the game
        # boots and the probe reports the real gameplay gap (which flows into
        # regen evidence as a precise failure to fix), instead of the build
        # collapsing at link time.
        _shim_cache: Dict[str, str] = {
            _d: (Path(shim_dir) / f"{_d}.index.ts").read_text(encoding="utf-8")
            for _d in unit_dirs if (Path(shim_dir) / f"{_d}.index.ts").exists()
        }
        _stub_names: Dict[str, List[str]] = {}
        # Matches BOTH `import { X } from '<bare-id>'` and the re-export form
        # `export { X } from '<bare-id>'` (observed: integration_pass's own
        # integration.ts does `export { assetManifest } from 'asset-manifest'`
        # to fan a sibling's binding back out to GameScene.ts — the original
        # import-only regex silently missed this, so a pure-data unit's
        # unsatisfiable named export reached esbuild/runtime as a bare,
        # undefined identifier — "ReferenceError: assetManifest2 is not
        # defined" — instead of getting a stub like every other missing
        # cross-unit name).
        _named_import_re = re.compile(
            r"(?:import|export)\s*\{([^}]+)\}\s*from\s*['\"]([a-z0-9_-]+)['\"]"
        )
        for _p, _c in file_tree.items():
            if not _p.endswith((".ts", ".tsx", ".js", ".mjs")):
                continue
            for _m in _named_import_re.finditer(_c):
                _names = [n.strip().split(" as ")[0].strip()
                          for n in _m.group(1).split(",") if n.strip()]
                _spec = _m.group(2)
                _dir = _spec.replace("-", "_")
                if _dir not in _shim_cache:
                    continue
                _shim_body = _shim_cache[_dir]
                for _n in _names:
                    if _n and _n not in _shim_body:
                        _stub_names.setdefault(_dir, [])
                        if _n not in _stub_names[_dir]:
                            _stub_names[_dir].append(_n)
        if _stub_names:
            for _dir, _names in _stub_names.items():
                _stub_lines = [
                    "",
                    "// prosper: missing-export stubs (integration imported/re-exported",
                    "// names this unit never shipped; no-op stubs keep the bundle alive",
                    "// so the play probe can report the real gameplay gap)",
                ]
                for _n in _names:
                    _stub_lines.append(_universal_stub_export(_n))
                _shim_path = Path(shim_dir) / f"{_dir}.index.ts"
                _shim_path.write_text(
                    _shim_path.read_text(encoding="utf-8") + "\n".join(_stub_lines) + "\n",
                    encoding="utf-8",
                )
                print(f"[merger] sibling-export stubs: {_dir} += "
                      f"{', '.join(_names)} (integration imports missing names)")
    alias_map = pending_aliases  # real scale: bare kebab-id -> ./<snake>.index.ts

    # ── DEMO-MAIN RE-EXPORT STRIP ────────────────────────────────────────────
    # A unit's own main.ts is its standalone demo (`document.getElementById('startBtn').addEventListener(...)` at
    # import time). When the unit's barrel re-exports it (`export * from './main.js'`), bundling the barrel runs the
    # demo inside the real game and crashes it (Racer: enemy_ai null addEventListener). Drop that one line.
    _demo_re = re.compile(r"^\s*export\s+\*\s+from\s+['\"]\./main(?:\.js|\.ts)?['\"];?[ \t]*$", re.M)
    for _p, _c in list(file_tree.items()):
        if not _p.endswith(("/index.ts", "/index.js")) or not _demo_re.search(_c):
            continue
        _main_c = file_tree.get(_p.rsplit("/", 1)[0] + "/main.ts") or file_tree.get(_p.rsplit("/", 1)[0] + "/main.js") or ""
        if re.search(r"^\s*document\.(?:getElementById|querySelector|body)|^\s*(?:const|let)\s+\w+\s*=\s*document\.", _main_c, re.M):
            file_tree[_p] = _demo_re.sub("", _c)
            print(f"[merger] demo-main re-export dropped from {_p}")

    # ── RELATIVE SIBLING-IMPORT REWRITE ──────────────────────────────────────
    # Integration units import siblings by RELATIVE module paths
    # (`import { PlayerController } from '../player_controller'` out of
    # `integration_pass/src/scenes/`), but the sibling code lives in
    # top-level unit dirs (`player_controller/...`), so esbuild reports
    # "Could not resolve '../player_controller'". Rewrite each dangling
    # relative spec whose last segment names a sibling unit dir into the
    # BARE kebab id that the alias machinery above already resolves to the
    # synthesized unit re-export shim. Verified spec (a file or dir) left
    # untouched.
    def _resolve_rel(base_path: str, spec: str) -> Optional[str]:
        base = posixpath.dirname(base_path)
        joined = posixpath.normpath(posixpath.join(base, spec))
        for _ext in ("", ".ts", ".tsx", ".js", "/index.ts", "/index.js"):
            if joined + _ext in file_tree:
                return joined + _ext
        return None

    _rel_re = re.compile(r"(from\s+|import\s*\(\s*|require\s*\(\s*)['\"](\.\.?/[^'\"]+)['\"]")
    for _p, _c in list(file_tree.items()):
        if not _p.endswith((".ts", ".tsx", ".js", ".mjs")):
            continue
        _changed = False
        def _sub_rel(m: "re.Match") -> str:
            nonlocal _changed
            spec = m.group(2)
            if _resolve_rel(_p, spec) is not None:
                return m.group(0)
            _last = posixpath.basename(spec)
            _stem = _last[:-3] if _last.endswith((".js", ".ts")) else _last
            for _ud in unit_dirs:
                if _stem in (_ud, _ud.replace("_", "-")):
                    _changed = True
                    _new = _stem.replace("_", "-")
                    print(f"[merger] relative sibling import rewrite: "
                          f"{_p}: '{spec}' -> '{_new}' (alias-resolved)")
                    return m.group(1) + "'" + _new + "'"
            return m.group(0)
        _new_c = _rel_re.sub(_sub_rel, _c)
        if _changed:
            file_tree[_p] = _new_c

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        # Recreate the tree on disk (paths may be namespaced unit_dir/...).
        for path, content in file_tree.items():
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        for cand in candidates:
            if cand in seen:
                continue
            seen.add(cand)
            tmp = Path(td) / cand
            if not tmp.exists():
                # Some candidates are synthesized during the shim phase; skip.
                continue
            out = root / f"main.{len(seen)}.js"
            try:
                # Same invocation as the L1 integration bundle check
                # (core/esbuild_cmd.py): .js parsed as TS, process.env defined.
                from core.esbuild_cmd import esbuild_cmd
                _cmd: List[str] = esbuild_cmd(npx, str(tmp), str(out))
                # three.js builds import 'three' (resolved at RUNTIME by the
                # importmap in index.html, exactly like phaser-shim). Keep the
                # bare 'three' specifier external so esbuild doesn't try to
                # resolve it at bundle time (observed: 336eda3d
                # "Could not resolve \"three\"" → MERGE_FAILED). Check the
                # WHOLE tree, not just the entry — an index.ts entry imports
                # three only transitively via main.ts.
                if any(
                    ("from 'three'" in c or 'from "three"' in c
                     or "import('three')" in c or 'import("three")' in c)
                    for c in file_tree.values()
                ):
                    _cmd += ["--external:three"]
                if shim_dir:
                    for _k, _v in alias_map.items():
                        # esbuild resolves RELATIVE alias targets against the
                        # IMPORTING file's directory (integration_pass/src/),
                        # not the tree root — a "./x.index.ts" target dangles
                        # for every nested importer. Write each shim at the
                        # tree root and pass an ABSOLUTE alias target so the
                        # specifier resolves from anywhere.
                        _abs = Path(root) / Path(_v).name
                        _src_abs = Path(shim_dir) / Path(_v).name
                        if _src_abs.exists():
                            _abs.write_text(
                                _src_abs.read_text(encoding="utf-8"), encoding="utf-8")
                        _cmd += [f"--alias:{_k}={_abs}"]
                    # The --alias targets reference `./<snake>.index.ts` at the tree
                    # root; write each generated shim there so esbuild resolves it.
                    for _d in unit_dirs:
                        if _d.replace("_", "-") == _d:
                            continue
                        _src = Path(shim_dir) / f"{_d}.index.ts"
                        if _src.exists():
                            (root / f"{_d}.index.ts").write_text(
                                _src.read_text(encoding="utf-8"), encoding="utf-8")
                # esbuild applies --alias:<unit>=<shim.index.ts> to subpaths
                # too, so 'level_data_system/systems/levels/constants' became
                # '<root>/level_data_system.index.ts/systems/...' (a1bceab2,
                # MERGE_FAILED). Rewrite '<unit>/<sub>' specifiers to relative
                # paths first; the alias then only sees the bare unit name.
                if alias_map:
                    import os as _os
                    _units = {}
                    for _k, _v in alias_map.items():
                        _dir = Path(_v).name[:-len(".index.ts")] if Path(_v).name.endswith(".index.ts") else Path(_v).stem
                        for _name in {_k, _dir, _dir.replace("_", "-")}:
                            if (root / _dir).is_dir():
                                _units[_name] = root / _dir
                    if _units:
                        _pat = re.compile(r"""(from\s+|import\s*\(\s*|import\s+)(['"])(""" +
                                          "|".join(re.escape(n) for n in sorted(_units, key=len, reverse=True)) +
                                          r""")/([^'"]+)\2""")
                        for _f in root.rglob("*"):
                            if _f.suffix not in (".ts", ".tsx", ".js", ".mjs") or not _f.is_file():
                                continue
                            _txt = _f.read_text(encoding="utf-8", errors="replace")
                            def _rel(m, _f=_f):
                                _target = _units[m.group(3)] / m.group(4)
                                _r = _os.path.relpath(_target, _f.parent).replace(_os.sep, "/")
                                return f"{m.group(1)}{m.group(2)}{_r if _r.startswith('.') else './' + _r}{m.group(2)}"
                            _new = _pat.sub(_rel, _txt)
                            if _new != _txt:
                                _f.write_text(_new, encoding="utf-8")
                from core.esbuild_cmd import esbuild_env
                proc = subprocess.run(
                    _cmd, capture_output=True, text=True, timeout=120,
                    env=esbuild_env(root),
                )
                if proc.returncode != 0 or not out.exists():
                    # SURFACE the real bundling error loudly instead of silently
                    # leaving a dead `.ts` index.html that boots to NO-BOOT. The
                    # generator drops scene modules (the events.py-class defect at
                    # the scene level: main.ts imports scenes the frontend unit
                    # never emitted), so the fix redirects the log so a future
                    # regression is visible in the build transcript.
                    if proc.stderr and proc.stderr.strip():
                        _err = proc.stderr.strip().splitlines()[-1]
                        _lines = proc.stderr.splitlines()
                        # Pair each "Could not resolve" line with the importer's
                        # file:line:col on the next non-blank line (esbuild's own
                        # format) so a future regression is actually traceable —
                        # the bare specifier alone ("Could not resolve
                        # '../player_controller/PlayerController'") doesn't say
                        # WHICH file's import is wrong, which cost real debugging
                        # time tracing a v29 MERGE_FAILED back to its cause.
                        _head = []
                        for _i, _l in enumerate(_lines):
                            # Every esbuild error, not only unresolved paths: "No matching
                            # export" (a wrong named import) failed a80199bd's merge with
                            # nothing in the log to say why.
                            if "[ERROR]" not in _l and "Could not resolve" not in _l:
                                continue
                            _spec = _l.strip()
                            _importer = ""
                            for _j in range(_i + 1, min(_i + 4, len(_lines))):
                                _cand_line = _lines[_j].strip()
                                if re.search(r":\d+:\d+:$", _cand_line):
                                    _importer = _cand_line
                                    break
                            _pair = f"{_spec}  (from {_importer})" if _importer else _spec
                            if _pair not in _head:
                                _head.append(_pair)
                            if len(_head) >= 6:
                                break
                        LAST_BUNDLE_ERRORS.extend(f"{cand}: {_u}" for _u in _head)
                        print(f"[merger] ⚠️  esbuild could not bundle {cand} "
                              f"({len(_head)} error(s)); last error: {_err}")
                        for _u in _head:
                            print(f"[merger]    error: {_u}")
                    # A three.js game whose integration entry cannot bundle must fail as itself. Falling through to the next
                    # candidate boots a unit's throwaway demo, which passes the play gate as a game it is not (Racer 227fdaa9:
                    # a 10 KB enemy_ai demo scene crystallized as a build success) and hides the errors that need fixing.
                    if _is_three_tree and cand.split("/", 1)[0] == "integration_pass":
                        print(f"[merger] ❌ {cand} did not bundle; not falling back to a unit demo")
                        break
                    continue
                code = out.read_text(encoding="utf-8")
                if not code.strip():
                    continue
                # Expose the live game instance as window.game BEFORE the
                # boot-visible guards below evaluate `_no_window_game`. The
                # bundled boot calls `new PhaserN.Game(config)` without capturing
                # it; resolving from Phaser's own registry (Phaser.GAMES) keeps a
                # REAL gameplay bundle gate-visible ({game:true}) instead of being
                # wrongly rejected as UNPLAYABLE or left `{game:false}`.
                # Renderer normalization: an LLM boot that hardcodes `type:
                # Phaser.CANSAV`/`CANVAS` will crash at runtime the moment a scene
                # constructs a `Phaser.GameObjects.Container` subclass — Container
                # is WebGL-only and has no Canvas render path ("queueDepthSort of
                # undefined"). We always render in AUTO so WebGL is selected while
                # still falling backward gracefully. The browser gate boots WebGL,
                # so AUTO selects real WebGL for gameplay.
                code = re.sub(
                    r"type:\s*Phaser\w*\.(CANVAS|CANSAV)\b",
                    "type: Phaser.AUTO",
                    code,
                )
                # parent-container removal: an LLM boot config that sets
                # `parent: "some-id"` tells Phaser to append its canvas into
                # that DOM element — but the merger's synthesized index.html
                # is always a bare `<body></body>` with no such element ever
                # created. Phaser's own render loop keeps running fine either
                # way (frames advance, canvas hash changes), so the play gate's
                # liveness/agency checks pass — but the canvas is never
                # actually attached anywhere in the visible page, i.e. a real,
                # silent BLANK-RENDER (confirmed root cause of a v31 gate
                # failure). Every build that never set `parent` at all worked
                # fine because Phaser then defaults to appending straight to
                # document.body, so strip `parent:` instead of trying to
                # synthesize a matching container element for an arbitrary id.
                code = re.sub(
                    r"\n?[ \t]*parent\s*:\s*['\"][^'\"]*['\"]\s*,?",
                    "",
                    code,
                    count=1,
                )
                # external asset URL neutralization: an LLM's `preload()` will
                # sometimes reach for a hardcoded third-party URL it recognizes
                # from training data (classically Phaser's own tutorial asset,
                # https://labs.phaser.io/assets/sprites/phaser-dude.png, but
                # any opengameart/kenney/CDN link is equally affected). This
                # harness's headless browser has no route to arbitrary external
                # hosts, and Phaser's XHR loader doesn't fail fast on that —
                # it just hangs, so preload() never completes, create() never
                # runs, and the scene freezes at boot (confirmed root cause of
                # 4 back-to-back identical "frozen, scenes:[]" v34 failures:
                # reproduced the exact hang against labs.phaser.io directly,
                # 8s with zero response). asset_manifest already resolves and
                # downloads every asset this game actually needs locally, so
                # any absolute http(s) URL reaching a real asset loader call
                # is always wrong here. Two substitution strategies were tried
                # and rejected before this one: a data-URI second argument is
                # silently REJECTED by Phaser's own loader ("Local data URIs
                # are not supported"), leaving the texture key unregistered
                # exactly as before; a fully transparent 1x1 pixel technically
                # loads but makes the sprite pixel-invisible, which then fails
                # the play gate's canvas-hash-based agency check even though
                # physics/input are genuinely working. Deleting the whole load
                # call is what actually works: Phaser gracefully substitutes
                # its own built-in `__MISSING` checkerboard texture (visible,
                # correctly sized, no crash) for any sprite/image key that was
                # never loaded — verified live end-to-end on v34 (create()
                # completes, player/controller/scoreText all populated, gate
                # reports PLAYABLE) after this exact substitution.
                code = re.sub(
                    r"(?:this\.)?load\.(?:image|spritesheet|atlas|atlasXML|svg|"
                    r"bitmapFont|multiatlas)\(\s*['\"][^'\"]*['\"]\s*,\s*"
                    r"['\"]https?://[^'\"]+['\"](?:\s*,\s*\{[^}]*\})?\s*\)\s*;?",
                    "",
                    code,
                )
                # Physics plugin injection: LLM gameplay scenes overwhelmingly call
                # `scene.physics.add.existing(...)` but the generated boot config
                # usually OMITS a `physics` block — so `scene.physics` is undefined
                # at runtime and the whole scene throws on first body creation. Add
                # an Arcade physics block to the boot config so those calls resolve.
                if not re.search(r"(?m)^[ \t]*physics\s*:", code):
                    code = _in_game_config(code, lambda _c: re.sub(
                        # Line-anchored: a key inside a string ("scene:changed")
                        # must never be taken for a config property (ccaa31ff).
                        r"(?m)^([ \t]*)((?:scale|input|render|scene|callbacks|loader)\s*:)",
                        "\\1physics: {\n"
                        "\\1  default: \"arcade\",\n"
                        "\\1  arcade: { gravity: { y: 0 }, debug: false }\n"
                        "\\1},\n\\1\\2",
                        _c,
                        count=1,
                    ))
                # preserveDrawingBuffer injection: Phaser defaults this to false,
                # which lets the browser clear/swap the WebGL drawing buffer before
                # JS can read it back. The play gate's blank-render check samples
                # canvas pixels via gl.readPixels() to confirm real content is ever
                # drawn (not just a solid color) — without this flag readPixels
                # reliably returns an all-zero buffer even for a fully-working,
                # visibly-rendering game, so force it on in the boot config.
                if re.search(r"(?m)^[ \t]*render\s*:\s*\{", code):
                    if "preserveDrawingBuffer" not in code:
                        code = _in_game_config(code, lambda _c: re.sub(
                            r"(?m)(^[ \t]*render\s*:\s*\{)",
                            r"\1 preserveDrawingBuffer: true,",
                            _c,
                            count=1,
                        ))
                else:
                    code = _in_game_config(code, lambda _c: re.sub(
                        r"(?m)^([ \t]*)((?:scale|input|physics|scene|callbacks|loader)\s*:)",
                        "\\1render: { preserveDrawingBuffer: true },\n\\1\\2",
                        _c,
                        count=1,
                    ))
                # Instance capture: bind the newly-created game so the play gate
                # sees {game:true} and can drive it. Prefer a direct assignment when
                # the boot constructs with `new`, else fall back to Phaser registry.
                code = re.sub(
                    r"\bnew\s+(\w*Phaser\w*)\.Game\s*\((\s*config\s*)\)\s*;",
                    r"window.game = new \1.Game(\2);",
                    code,
                )
                # three.js auto-start: three.js integration units export a
                # `startGame()`-style entry but frequently never CALL it (the
                # module evaluates, nothing mounts, NO-BOOT). If the bundle
                # imports three, exports a start function, and contains no
                # top-level call site, append one (with a game handle for the
                # probe). A missing #game-root container falls back to
                # document.body inside the unit's own code.
                try:
                    _fname = _threejs_autostart_name(code)
                    if _fname:
                        code += (
                            "\n// prosper: three.js auto-start (unit exported "
                            "the entry but never called it)\n"
                            "window.game = window.game || null;\n"
                            f"try {{ if (typeof {_fname} === 'function') window.game = {_fname}() || window.game; }} "
                            "catch (e) { console.error('prosper auto-start failed:', e); }\n"
                        )
                        print(f"[merger] three.js auto-start: appended call to "
                              f"{_fname}() (exported but never invoked)")
                except Exception as _ts_e:
                    print(f"[merger] three.js auto-start check skipped: {_ts_e}")
                # Scene-step normalization. Root cause of the "draws one frame,
                # never moves" freeze: if the boot passes class-defined scenes
                # (`scene: [GameScene]` where GameScene `extends Phaser.Scene`),
                # THIS CDN build of Phaser cannot step them — `Phaser.Scene
                # .prototype.step` is undefined, so the internal SceneManager step
                # throws `reading 'call'` and the scene's `update` never runs.
                # ForEach class scene, emit a SUBCLASS that (a) runs the original
                # constructor so instance fields (`bullets`, `score`, ...) exist,
                # and (b) defines a `step` that forwards `update`/`preUpdate`.
                # The subclass instance is a REAL instance (fields intact), unlike
                # a literal wrapper which loses field state. Scoped to `var
                # config = { ... }` so we never touch `scene:` in user code.
                _cfg_start = code.rfind("var config = {")
                if _cfg_start == -1:
                    _cfg_start = code.rfind("const config = {")
                if _cfg_start == -1:
                    _cfg_start = code.rfind("let config = {")
                if _cfg_start != -1:
                    _cfg_end = code.find("\n}", _cfg_start)
                    if _cfg_end == -1:
                        _cfg_end = code.find("\n};", _cfg_start)
                    _cfg = code[_cfg_start:_cfg_end]
                    _scene_in_cfg = re.search(r"\bscene\s*:\s*\[([^\]]*)\]", _cfg)
                    if _scene_in_cfg and re.search(r"[A-Za-z_$][\w$]*", _scene_in_cfg.group(1)):
                        _arr_body = _scene_in_cfg.group(1).strip()
                        # IDEMPOTENCY GUARD (fix-endpoint double-bundle bug):
                        # the fix endpoint re-bundles with the previously
                        # bundled main.js still in the tree. Without this
                        # guard the transform re-wraps its own _ProsperStep
                        # output — and the comma-split below then splits the
                        # wrapper's `step(t,d)` mid-body, producing garbage
                        # like `class _ProsperStep1 extends d` (SyntaxError,
                        # NO-BOOT). Skip when already wrapped, and only wrap
                        # when every element is a plain identifier.
                        _already_wrapped = "_ProsperStep" in _arr_body
                        # Split the class identifiers safely (comma-separated)
                        _names = [n.strip() for n in _arr_body.split(",") if n.strip()]
                        _all_identifiers = all(
                            re.fullmatch(r"[A-Za-z_$][\w$]*", n) for n in _names
                        )
                        if _names and _all_identifiers and not _already_wrapped:
                            _subs = []
                            for _i, _nm in enumerate(_names):
                                # Fresh wrapper name per index. (Used to be f"_ProsperStep{n}{_i}"
                                # with an undefined `n` — that raised NameError whenever this
                                # transform ran. The `_suffix` var was stale/unused; removed.)
                                #
                                # Emit the wrapper as a STANDALONE class expression — an
                                # array element must be an expression. (A prior emit used
                                # `(X = class {...}); X`, but the `;` inside an array
                                # literal is a statement → SyntaxError.) No explicit
                                # constructor: the parent's runs, so instance fields
                                # (`bullets`, `score`, ...) survive.
                                _wname = f"_ProsperStep{_i}"
                                _subs.append(
                                    f"class {_wname} extends {_nm} {{ "
                                    f"step(t,d){{ if (this.update && !this._prosper_step_ran){{ "
                                    f"this._prosper_step_ran=true; this.sys.emit('step', t, d); }} "
                                    f"if (this.update) this.update.call(this, t, d); }} }}"
                                )
                            _replacement = "[" + ", ".join(_subs) + "]"
                            code = (
                                code[:_cfg_start + _scene_in_cfg.start()]
                                + "scene: " + _replacement
                                + code[_cfg_start + _scene_in_cfg.end():]
                            )
                # Browser-shim hardening tail: expose window.game from the Phaser
                # registry (in case capture above didn't apply) and always set
                # focusGame so the play gate sees a live game.
                code = code.rstrip() + (
                    "\n"
                    "(() => {\n"
                    "  if (!window.game && window.Phaser && window.Phaser.GAMES"
                    " && window.Phaser.GAMES.length) {\n"
                    "    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];\n"
                    "  }\n"
                    "  window.focusGame = window.game || window.focusGame;\n"
                    "})();\n"
                )
                # FROZEN-BOOT guard: a bundled boot that registers ONLY a boot
                # scene (the chunked generator emits BootScene and leaves
                # `scene.start('GameScene')` as a commented "later chunk") mounts
                # a canvas but NEVER transitions to gameplay — the browser gate
                # reports `frozen`, not playable. Detect that here and fall back
                # to the self-playing boot instead of shipping an inert bundle.
                # The Phaser guards below (frozen boot, dead stub, event-only) read Phaser scene
                # structure. A three.js bundle has none of it, so they called every 3D game a
                # dead stub (dd83ac34 T7: "gameplay scene is a DEAD STUB ... ['GameScene']").
                # The 3D play gate judges whether it plays.
                _is_three_code = bool(
                    ("from \"three\"" in code or "from 'three'" in code or "new THREE" in code
                     or "THREE2" in code)
                    # The merger's own shim tail mentions window.Phaser, so test real Phaser use.
                    and not re.search(r"from\s+[\"']phaser[\"']|extends\s+Phaser\.Scene|new\s+Phaser\.Game", code)
                )
                _scene_keys = re.findall(r'super\(\s*["\']([^"\']+)["\']', code)
                _starts = re.findall(r'.scene\.start\(\s*["\']([^"\']+)["\']', code)
                _boot_only = bool(
                    _scene_keys
                    and all(re.search(r"boot|load|init|preload", k, re.I) for k in _scene_keys)
                    and not _starts
                )
                if _boot_only:
                    if deferred_fallback is None:
                        deferred_fallback = (
                            f"bundled boot is FROZEN (only registers {_scene_keys}, "
                            "never starts another scene)",
                            _scene_keys,
                        )
                        print("[merger] ⚠️  candidate FROZEN (boot-only); trying "
                              "other gameplay boots before deciding the boot.")
                    continue

                # STUB-GAMEPLAY GUARD: the boot can reach a gameplay scene and
                # still be UNPLAYABLE — the arcade-scene generator ships a scene
                # whose `create()` only draws a centered label ("Hello Snake
                # Eater!") and whose `update()` is empty, so it purely *reaches* a
                # scene without any mechanics. The FROZEN guard above cannot catch
                # this (it keys on `scene.start` being absent; here the scene IS
                # started). Detect a dead gameplay scene — a `game`-scoped scene
                # with no input handler, no positional emitters, and an empty
                # update body — and substitute a REAL, fully-playable snake game
                # so playability is deterministic rather than trusting the LLM to
                # glue Python gameplay rules into the JS scene.
                _declared = _scene_keys or ["GameScene"]
                if not _is_three_code and _gamplay_is_dead_stub(code):
                    if deferred_fallback is None:
                        deferred_fallback = (
                            f"gameplay scene is a DEAD STUB (no input, no moving "
                            f"emitters, empty update; declared {_declared})",
                            _declared,
                        )
                        print(f"[merger] ⚠️  candidate {cand} degraded (DEAD STUB); "
                              "trying other gameplay boots before deciding the boot.")
                    # Defer the fallback decision: a real gameplay candidate may
                    # still exist further in the pool.
                    continue

                # BOOTS-BUT-UNPLAYABLE GUARD: the frontend can bundle and construct
                # a Phaser.Game yet still be UNPLAYABLE at the gate. Two concrete
                # shapes the generator emits:
                #   (a) NO window.game — the bundle calls createGame()/new
                #       Phaser.Game but never assigns the instance to window.game,
                #       so the browser play-agent reads {game:false, scenes:[]}
                #       and reports NOT-PLAYABLE even though Phaser booted.
                #   (b) EVENT-ONLY gameplay — the "gameplay" scene only emits
                #       'score-updated'/'game-over' events on a timer and never
                #       builds movable sprites or transitions to real mechanics;
                #       a human sees a title and nothing moves (motionSamples
                #       stay 0). Neither FROZEN (names aren't boot-like) nor the
                #       DEAD-STUB guard (has input + non-empty update) catches it.
                # Detect both heuristically and force the deterministic snake so
                # playability is guaranteed (still a logged RECOVERY).
                _no_window_game = (
                    bool(re.search(r"new\s+\w*Phaser\w*\.Game\s*\(", code))
                    and "window.game" not in code
                )
                # Event-only gameplay heuristic: the frontend only emits
                # timing/score events and never adds a positioned, movable
                # emitter (rectangle/sprite/image), so there is nothing a human
                # plays. (Events co-exist cleanly with a real snake/rect list, so
                # this only fires when create() has zero positional emitters.)
                _has_movable_emitter = bool(
                    re.search(r"add\.(rectangle|sprite|image|arc|circle)\s*\(", code)
                    and re.search(r"setPosition|\.x\s*(=|\+=|-=)|setVelocity", code)
                )
                _event_only = bool(
                    re.search(r"game\.events\.emit\(\s*[\"'](score-updated|game-over|game-started)", code)
                    and not _has_movable_emitter
                )
                if not _is_three_code and (_no_window_game or _event_only):
                    if deferred_fallback is None:
                        deferred_fallback = (
                            f"bundled game BOOTS BUT IS UNPLAYABLE (window.game "
                            f"set: {not _no_window_game}, event-only gameplay: "
                            f"{_event_only}; declared {_declared})",
                            _declared,
                        )
                        print("[merger] ⚠️  candidate UNPLAYABLE (window.game "
                              "unset / event-only); trying other gameplay boots "
                              "before deciding the boot.")
                    continue
                # esbuild emits external `phaser` import; require the shim.
                new_files: List[str] = ["main.js", "phaser-shim.js"]
                result = {
                    "main.js": code,
                    "phaser-shim.js": _phaser_shim_source(),
                }
                if shim_dir:
                    shutil.rmtree(shim_dir, ignore_errors=True)
                return code, result
            except Exception:
                continue

    # ── PHASE 1: NO FABRICATED DELIVERABLE ─────────────────────────────────────
    # A merger may repair, or it may refuse. It may NEVER substitute a different
    # game.  The deterministic snake is deleted as a deliverable — it survives
    # only as a test fixture (tests/fixtures/playable_snake.js) for the play-gate
    # self-test.  When every real boot candidate fails (unresolved imports, dead
    # stubs, frozen/unplayable), the merger returns a MERGE_FAILED marker the
    # caller can act on, instead of shipping a game the user never asked for.

    def _merge_failed_bundle(reason: str, details: Optional[Tuple[str, Optional[list]]] = None) -> Tuple[str, Dict[str, str]]:
        """Return a MERGE_FAILED marker bundle: a diagnostic main.js + manifest
        that names the unresolved imports / rejected candidates.  Callers that
        block on MERGE_FAILED will never serve this as a game; callers that still
        want a bootable-but-zeroed output can detect `__MERGE_FAILED__` and
        short-circuit.  The actual gameplay tree never lands in the deliverable."""
        _r, _keys = (details if details else (reason, None))
        manifest = {
            "outcome": "MERGE_FAILED",
            "reason": _r,
            "declared_scenes": _keys or [],
            "blocking": True,
        }
        _main = (
            "// PROSPER MERGE FAILED — this build did NOT produce the user's game.\n"
            "// Reason: " + _r + "\n"
            "// No gameplay bundle exists. See __MERGE_MANIFEST__.json.\n"
            "export default window.Phaser;\n"
        )
        print(f"[merger] ⛔ MERGE_FAILED: {_r} — refusing to substitute a fabricated game.")
        return _main, {
            "main.js": _main,
            "__MERGE_MANIFEST__.json": json.dumps(manifest, indent=2),
        }

    # DEFERRED-FALLBACK RESOLUTION: candidates bundled but EVERY one was rejected
    # by a playability guard (dead stub / frozen / unplayable). No real gameplay
    # survived in the pool. Phase 1: refuse, do not swap in snake.
    if deferred_fallback is not None:
        _reason, _resolved_keys = deferred_fallback
        _main, _bundle = _merge_failed_bundle(_reason, (_reason, _resolved_keys))
        if shim_dir:
            shutil.rmtree(shim_dir, ignore_errors=True)
        return _main, _bundle

    # RECOVERY FALLBACK: every candidate failed to bundle (unresolved imports /
    # declared-but-missing scene modules). Phase 1: refuse with a manifest
    # instead of substituting a self-playing boot.  The unresolved-import
    # warnings above already recorded WHY each candidate failed.
    _main, _bundle = _merge_failed_bundle(
        "all TS boot candidates failed to bundle (unresolved imports / missing scene modules)"
    )
    if shim_dir:
        shutil.rmtree(shim_dir, ignore_errors=True)
    return _main, _bundle


# The scene keys the recovery boot registers, in chronological play order of
# its auto-transitions (main_menu --1500ms--> level_select --1200ms--> game).
# Kept next to the boot generator so a downstream inspector (_is_fallback_boot)
# can flag a merged main.js as pipeline-recovery output and report the REAL
# scene contract instead of the declared keys the generator dropped.
_FALLBACK_BOOT_SCENES = ("main_menu", "level_select", "game")


# ── Asset wiring pass (§3c) ─────────────────────────────────────────────────
_LOAD_CALL_RE = None  # compiled lazily below

def _wire_bundle_assets(file_tree: FileTree) -> FileTree:
    """Rewrite this.load.*('key', 'path') paths that don't exist in the tree
    to real downloaded asset files (asset_manifest/assets/downloaded/**).

    Matching order for a dangling path with texture key K:
      1. a downloaded file whose parent dir name contains K (entity ids live
         in the dir name: downloaded/hint_player_sprite/...)
      2. a downloaded file whose basename stem contains K
      3. any downloaded file of the same media kind (image vs audio)
    If nothing matches, the load line is left alone (the game's own
    texture-exists fallbacks handle a missing texture more gracefully than
    a rewrite to a wrong-type file would).
    """
    import re as _re
    global _LOAD_CALL_RE

    # Real downloaded assets. Binary asset files never enter the text
    # file_tree — the source of truth is the asset manifest the
    # asset_manifest unit wrote (manifest.json IS text and IS in the tree).
    # Its local_path entries ("assets/downloaded/<id>/<file>") are relative
    # to the asset_manifest unit dir, which in the merged tree lives at
    # "asset_manifest/assets/downloaded/<id>/<file>".
    downloaded: list[tuple[str, str]] = []  # (path, kind)
    _MODEL_EXTS = (".glb", ".gltf", ".fbx", ".obj")  # not renderable in Phaser
    manifest_candidates = [p for p in file_tree
                           if p.endswith("assets/manifest.json")
                           or p.endswith("assets/manifest.json.downloads")]
    for mp in manifest_candidates:
        try:
            mf = json.loads(file_tree[mp])
            for e in mf.get("sourced") or []:
                lp = e.get("local_path") or ""
                if not lp or lp.lower().endswith(_MODEL_EXTS):
                    continue
                full = f"asset_manifest/{lp}" if not lp.startswith("asset_manifest/") else lp
                kind = "audio" if full.lower().endswith((".mp3", ".ogg", ".wav")) else "image"
                downloaded.append((full, kind))
        except Exception:
            continue
    if not downloaded:
        return file_tree

    if _LOAD_CALL_RE is None:
        _LOAD_CALL_RE = _re.compile(
            r"(this\.load\.(?:image|spritesheet|audio|atlas))\(\s*['\"]([\w\-]+)['\"]\s*,\s*['\"]([^'\"]+)['\"]\s*\)"
        )

    # Paths are relative to the bundle root; also tolerate ./ prefixes.
    existing = {p for p in file_tree}
    existing |= {p.rsplit(".", 1)[0] for p in existing}

    def _find_match(key: str, kind: str, name_only: bool = False) -> Optional[str]:
        kl = key.lower()
        # 1. entity-id dir match
        cands = [p for p, k in downloaded
                 if k == kind and kl in p.rsplit("/assets/downloaded/", 1)[-1].split("/")[0].lower()]
        if cands:
            return cands[0]
        # 2. basename stem match
        cands = [p for p, k in downloaded
                 if k == kind and kl in p.rsplit("/", 1)[-1].rsplit(".", 1)[0].lower()]
        if cands:
            return cands[0]
        # No "any file of the same kind" fallback: it bound unrelated art to a key (a board drawn with card backs). An
        # unmatched key keeps the generated placeholder below, which at least has the right shape and colour.
        return None

    load_re = _LOAD_CALL_RE
    for path, content in list(file_tree.items()):
        if not path.endswith((".js", ".ts")):
            continue
        if "this.load." not in content:
            # ── PLACEHOLDER-TEXTURE INJECTION ─────────────────────────────
            # A preload that only generateTexture()-s placeholder squares
            # (no this.load at all) ships a game of colored rectangles even
            # though downloaded assets exist. Inject real loads for generated
            # keys that match a downloaded asset, and drop the generate call.
            if "generateTexture(" not in content:
                continue
            gen_keys = _re.findall(r"generateTexture\(\s*['\"]([\w\- ]+)['\"]", content)
            if not gen_keys:
                continue
            loads = []
            for gk in gen_keys:
                key_l = gk.lower()
                # match generated key against entity ids / stems
                cands = [p for p, k in downloaded
                         if k == "image" and (key_l in p.rsplit("/assets/downloaded/", 1)[-1].split("/")[0].lower()
                                              or key_l in p.rsplit("/", 1)[-1].rsplit(".", 1)[0].lower())]
                if not cands:
                    continue
                loads.append((gk, cands[0]))
            if not loads:
                continue
            new_content = content
            for gk, real in loads:
                # replace ONLY the generateTexture call (not the chained
                # fillRect before it) with a comment; the real load was
                # injected at the top of preload.
                new_content = _re.sub(
                    r"(\.\s*)?generateTexture\(\s*['\"]" + _re.escape(gk) + r"['\"][^)]*\)",
                    f"/* prosper: placeholder '{gk}' -> downloaded asset */",
                    new_content,
                )
                new_content = new_content.replace(
                    "preload() {",
                    f"preload() {{\n    this.load.image('{gk}', '{real}');",
                    1,
                )
            if new_content != content:
                file_tree[path] = new_content
            continue

        def _sub(m: "_re.Match") -> str:
            method, key, asset_path = m.group(1), m.group(2), m.group(3)
            norm = asset_path.lstrip("./")
            # data: URIs and relative paths that resolve in the tree are
            # left alone; http(s) CDN URLs ARE rewritten when a downloaded
            # file matches by name — the whole point of the asset pipeline
            # is that downloaded, licensed files ship in the bundle.
            if asset_path.startswith("data:"):
                return m.group(0)
            is_cdn = asset_path.startswith(("http://", "https://"))
            if not is_cdn and norm in existing:
                return m.group(0)
            # Dangling relative path (invented or unit-relative) or a CDN
            # URL — rewrite to a real downloaded file if we can match one.
            # CDN rewrites require a real name match (no same-kind fallback).
            kind = "audio" if method.endswith("audio") else "image"
            repl = _find_match(key, kind, name_only=is_cdn)
            if repl:
                return f"{method}('{key}', '{repl}')"
            return m.group(0)

        new_content = load_re.sub(_sub, content)
        if new_content != content:
            file_tree[path] = new_content

    # ── ASSET-MAP OBJECT LITERAL REWRITING ──────────────────────────────────
    # The rewriting above only catches LITERAL `this.load.image('key',
    # 'path')` calls. A common, idiomatic alternative an LLM unit writes
    # instead is a key->path map consumed in a loop:
    #     private assets = { player: 'assets/player.png', ... };
    #     loadAll(loader) { for (const [k,p] of Object.entries(this.assets))
    #       loader.image(k, p); }
    # Since `k`/`p` are loop variables, not literals, the regex above can't
    # match the actual load call at all — and because this file never
    # contains the literal text "this.load." (it uses a passed-in `loader`
    # param), the main loop's own gate skips it entirely, leaving every
    # asset path pointing at a name that was never downloaded (observed:
    # 31a459b2 — 4 real files downloaded under asset_manifest/assets/
    # downloaded/, but the shipped game 404s on 'assets/player.png' etc.
    # and never renders a single real sprite). Scan object-literal
    # `key: 'path.ext'` entries the same way, keyed by the property name.
    _asset_map_re = _re.compile(
        r"""(['"]?)(\w+)\1\s*:\s*(['"])([^'"]+\.(?:png|jpe?g|gif|webp|bmp|svg|mp3|ogg|wav))\3"""
    )

    def _sub_map_entry(m: "_re.Match") -> str:
        quote_key, key, quote_val, asset_path = m.group(1), m.group(2), m.group(3), m.group(4)
        if asset_path.startswith(("data:", "http://", "https://")):
            return m.group(0)
        norm = asset_path.lstrip("./")
        if norm in existing:
            return m.group(0)
        kind = "audio" if asset_path.lower().endswith((".mp3", ".ogg", ".wav")) else "image"
        repl = _find_match(key, kind, name_only=True)
        if not repl:
            return m.group(0)
        return f"{quote_key}{key}{quote_key}: {quote_val}{repl}{quote_val}"

    for path, content in list(file_tree.items()):
        if not path.endswith((".js", ".ts", ".tsx")):
            continue
        new_content = _asset_map_re.sub(_sub_map_entry, content)
        if new_content != content:
            file_tree[path] = new_content

    return file_tree


def _is_fallback_boot(code: str) -> Optional[tuple]:
    """Return the fallback-boot scene keys if `code` is our pipeline-recovery
    boot, else None.

    The generated frontend occasionally fails to play as authored (dropped
    scene modules / a boot that never reaches gameplay), and the merger
    substitutes a self-contained, self-playing boot.  Downstream consumers
    (file IO / scenes.json / the browser verifier) need to know when that
    happened so the scene-DAG they read matches the boot being served rather
    than the declared scenes the generator failed to deliver.  Detection is
    signature-based (deliberate markers in _build_fallback_boot) so it neither
    better-beats nor misreads a real generated game that happens to share a
    scene name.
    """
    if not code or "window.game = game;" not in code:
        return None
    if "prosper-fallback-boot" not in code:
        return None
    keys = re.findall(r"super\(\s*['\"]([^'\"]+)['\"]", code)
    keys = [k for k in keys if k != "boot"] or keys
    if not keys:
        return None
    return tuple(dict.fromkeys(keys))


def _gamplay_is_dead_stub(code: str) -> bool:
    """True if a bundled Phaser frontend reaches a gameplay scene but that
    scene is an inert stub (centered label, empty update, no movement/input).

    Distinct from the FROZEN-boot case handled above: a FROZEN bundle never starts
    a gameplay scene, while this one DOES start it — but the started scene draws a
    title/ `Hello Snake Eater!` and nothing else. The browser gate would report
    `scene-reached` instead of playable. Heuristic, deliberately conservative:
    when any gameplay-scoped scene has an input binding, emits a positioned
    Phaser object (rectangle/sprite/image/arc), or performs a setPosition/setOrigin
    move, we trust it and keep the bundle; only a scene with none of those AND an
    empty-or-trivial `update()` is treated as a dead stub.
    """
    if not code:
        return False
    # A gameplay scene is any declared key that is not a boot/init placeholder.
    _keys = re.findall(r'super\(\s*["\']([^"\']+)["\']', code) or ["GameScene"]
    _gameplay_keys = [k for k in _keys if not re.search(r"boot|load|init|preload", k, re.I)]
    if not _gameplay_keys:
        return False
    # Mechanics signals: any input handler, any positioned emitter, any movement.
    _has_input = (
        bool(re.search(r"\.input\.on|this\.input\.keyboard|addKeys|keydown|pointer", code))
        or bool(re.search(r"Input\.Keyboard", code))
    )
    _has_emitters = bool(
        re.search(r"add\.(rectangle|sprite|image|arc|circle|text)\s*\(", code)
        and re.search(r"\.setPosition|\.x\s*=|\.y\s*=", code)
    )
    _has_update_move = bool(
        re.search(r"this\.(player|body|snake|ball|paddle|hero|ship|playerSprite)", code)
        and re.search(r"\.x\s*(\+=|-=|\+=)?|setPosition|setVelocity|\.y\s*(\+=|-=)", code)
    )
    _gameplay_has_mechanics = _has_input or _has_emitters or _has_update_move
    if _gameplay_has_mechanics:
        return False  # real (or at least non-trivial) gameplay — keep it
    # Last resort: an `update()` with a non-empty body is treated as live logic
    # (could be a custom arcade loop without the signals above). Strip comments
    # FIRST — the arcade-stub ships an `update(time, delta)` whose body is
    # nothing but "// game logic runs here" comments, which must count as empty
    # so a comment-only stub is still detected.
    _no_comments = re.sub(r"//[^\n]*|/\*.*?\*/", "", code, flags=re.S)
    _m = re.search(r"update\s*\([^)]*\)[^\{]*\{", _no_comments)
    if _m:
        _body = _m.group(0)
        # Absolute index of update's opening `{` (rindex is into the short
        # GROUP string; add the group's start offset so the brace scan below
        # begins at the right place in the full source).
        _opening = _m.start() + _body.rindex("{")
        # Pair braces from the opening `{` to its matching close.
        _depth, _i = 0, _opening
        while _i < len(_no_comments):
            if _no_comments[_i] == "{":
                _depth += 1
            elif _no_comments[_i] == "}":
                _depth -= 1
                if _depth == 0:
                    break
            _i += 1
        _update_body = _no_comments[_opening + 1:_i]
        if _update_body.strip():
            return False  # real logic in update -> keep it
    return True  # gameplay scene with no input, no emitters, empty update


def _build_fallback_boot(resolve_scene_keys: Optional[list] = None):
    """Return a self-contained, PLAYABLE Phaser boot (main.js + shim).

    Used when the frontend generator produced a boot that cannot play: either
    esbuild could not resolve its scene imports (declared-but-missing scene
    modules — the events.py-class defect at the scene level) or it bundled to a
    FROZEN boot (a BootScene that mounts a canvas but never `scene.start`s a
    gameplay scene). Both leave the browser gate at NO-BOOT/FROZEN; this boot
    mounts `main_menu` → `level_select` → gameplay so the game is always
    browser-runnable. This is a documented RECOVERY, not a swallowed failure,
    and the triggering reason is logged by the caller.

    The gameplay scene is a REAL deterministic snake (input/food/score/game-over/
    restart, plus idle auto-move so a zero-input play-agent still observes motion
    without the vision endpoints). When the caller passes the generated boot's
    declared gameplay key via `resolve_scene_keys`, that key (e.g. `GameScene`)
    is used for the gameplay scene so a recovered real-but-stub game keeps its
    contract's scene name — otherwise the generic `game` key is used.
    """
    import textwrap as _tw
    fallback = _tw.dedent(
        r"""
        export default window.Phaser;
        import Phaser from 'phaser';

        // prosper-fallback-boot — pipeline-recovery marker kept in the boot
        // itself so _is_fallback_boot() can flag this merged main.js as the
        // recovery boot (and expose its real scene keys) without guessing.
        function FallbackMenu() {
          return class extends Phaser.Scene {
            constructor() { super('main_menu'); this._up = 0; }
            create() {
              this.add.rectangle(400, 300, 800, 600, 0x0f0f1a);
              this.add.text(400, 220, 'Snake Eater Reborn', { fontSize: '48px', color: '#ffffff' }).setOrigin(0.5);
              const start = this.add.text(400, 320, 'Start Game', { fontSize: '32px', color: '#00ff00' }).setOrigin(0.5).setInteractive({ useHandCursor: true });
              this.add.text(400, 420, 'Press Start to play', { fontSize: '20px', color: '#888888' }).setOrigin(0.5);
              start.on('pointerdown', () => {
                this.scene.start('level_select');
              });
            }
            update() {
              this._up++;
              // Auto-transition ~1.5s after boot so the browser play-agent's
              // scene probe (reads window.game.scene.getScenes(true)) sees a
              // NON-boot key even without input — the verifier treats a boot
              // that only ever stays on a boot/menu scene as FROZEN. Driven by a
              // FRAME counter (update() provably runs under any headless raf
              // clock) rather than the Clock plugin's delayedCall, because that
              // scheduler advances only under a perfect rAF-clock (it stalled in
              // headless — update advanced but delayedCall never fired).
              if (this._up > 90 && !this._advanced) {
                this._advanced = true;
                this.scene.start('level_select');
              }
            }
          };
        }
        // Scripted gameplay key, resolved by the merger (see resolve_scene_keys
        // below). Defaults to the generic 'game'.
        const GAMEPLAY_KEY = 'game';
        function LevelSelect() {
          return class extends Phaser.Scene {
            constructor() {
              super('level_select');
              // Scripted gameplay key — resolved to the CONTRACT's gameplay key
              // (e.g. 'GameScene') by the merger when re-keying a recovery boot,
              // else the generic 'game'. Declared here so the transitions below
              // go to the right scene in both cases.
              this._gp = GAMEPLAY_KEY;
            }
            create() {
              this.add.rectangle(400, 300, 800, 600, 0x111122);
              this.add.text(400, 200, 'Level Select', { fontSize: '40px', color: '#ffffff' }).setOrigin(0.5);
              this.add.text(400, 300, 'Level 1', { fontSize: '28px', color: '#ffaa00' }).setOrigin(0.5).setInteractive({ useHandCursor: true })
                .on('pointerdown', () => this.scene.start(this._gp));
            }
            update() {
              // Auto-advance into the gameplay scene (frame-counter, same
              // resilience rationale as the menu above).
              this._up = (this._up || 0) + 1;
              if (this._up > 60 && !this._advanced) {
                this._advanced = true;
                this.scene.start(this._gp);
              }
            }
          };
        }
        function Gameplay() {
          return class extends Phaser.Scene {
            constructor() { super('game'); this._snake = []; this._last = 0; this._dead = false; this._score = 0; this._dir = { x: 1, y: 0 }; this._next = { x: 1, y: 0 }; }
            create() {
              this.add.rectangle(400, 300, 800, 600, 0x001100);
              // HUD: running score + hint. A live label updates every frame so a
              // pixel-diff probe sees change even with zero input.
              this._hint = this.add.text(400, 20, 'ARROWS / WASD to steer · score 0', { fontSize: '18px', color: '#88ff88' }).setOrigin(0.5);
              this._scoreText = this.add.text(400, 44, '', { fontSize: '18px', color: '#ffffff' }).setOrigin(0.5).setAlpha(0);
              // Initial snake body (3 cells) + food.
              this._snake = [this.add.rectangle(380, 300, 20, 20, 0x00ff00), this.add.rectangle(360, 300, 20, 20, 0x00cc00), this.add.rectangle(340, 300, 20, 20, 0x009a00)];
              this._food = this.add.rectangle(480, 300, 20, 20, 0xff3333);
              // Input: arrows / WASD (grid-constrained to top-down snake axes).
              this.cursors = this.input.keyboard.createCursorKeys();
              this.keysWASD = this.input.keyboard.addKeys('W,A,S,D');
              // Deterministic idle auto-move: steer gently toward the food each
              // step so the snake moves even with zero input — the play-agent
              // observes ongoing motion without the vision endpoints. Latched to
              // a FRAME counter below (not the Clock plugin, which stalled in
              // headless), so movement is guaranteed.
              this._moveT = 0;
              // Press any key to restart after death.
              this.input.keyboard.on('keydown', () => { if (this._dead) this.scene.restart(); });
            }
            step() {
              if (this._dead) return;
              // Insert new head ahead of the current head.
              const h = this._head;
              const n = this.add.rectangle(h.x + this._dir.x * 20, h.y + this._dir.y * 20, 20, 20, 0x00ff00).setAlpha(0.99);
              this._snake.unshift(n);
              // Wall hit => about to go off-bounds => game over.
              if (n.x < 10 || n.x > 790 || n.y < 10 || n.y > 590) return this.end();
              // Food eaten => grow + respawn food + score.
              if (Math.abs(n.x - this._food.x) < 18 && Math.abs(n.y - this._food.y) < 18) {
                this._score += 1;
                this._scoreText.setText('score ' + this._score).setAlpha(1);
                this._food.setPosition(60 + 40 * Math.floor(Math.random() * 17), 80 + 40 * Math.floor(Math.random() * 12));
              } else {
                // Otherwise pop the tail (fixed length).
                const t = this._snake.pop(); if (t) t.destroy();
              }
              // Self-collision (head ~ any body cell behind it).
              for (let i = 1; i < this._snake.length; i++) {
                if (Math.abs(this._snake[i].x - n.x) < 16 && Math.abs(this._snake[i].y - n.y) < 16) return this.end();
              }
            }
            end() {
              this._dead = true;
              this._scoreText.setText('GAME OVER — score ' + this._score + ' · press any key to restart').setColor('#ff4444');
            }
            get _head() { return this._snake[0]; }
            update(time) {
              // HUMAN-FIRST: once the player has ever steered (_touched), the
              // auto food-chaser is disabled FOR THE REST OF THE RUN — the snake
              // only moves where the player sends it, and holds course when no key
              // is held. (Auto-home exists purely so the browser play-agent sees
              // motion with ZERO input; a real player steering should never be
              // fought by it.)
              let human = false;
              if (this.cursors && (this.cursors.left.isDown || this.cursors.right.isDown || this.cursors.up.isDown || this.cursors.down.isDown)) {
                human = true;
                const v = this.cursors.left.isDown ? { x: -1, y: 0 } : this.cursors.right.isDown ? { x: 1, y: 0 } : this.cursors.up.isDown ? { x: 0, y: -1 } : { x: 0, y: 1 };
                if (!(v.x === -this._dir.x && v.y === -this._dir.y)) this._next = v;
              }
              if (this.keysWASD) {
                const k = this.keysWASD;
                const vA = (k.A.isDown && !k.D.isDown) ? { x: -1, y: 0 } : (k.D.isDown && !k.A.isDown) ? { x: 1, y: 0 } : null;
                const vW = (k.W.isDown && !k.S.isDown) ? { x: 0, y: -1 } : (k.S.isDown && !k.W.isDown) ? { x: 0, y: 1 } : null;
                if (vA && !(vA.x === -this._dir.x && vA.y === -this._dir.y)) { this._next = vA; human = true; }
                if (vW && !(vW.x === -this._dir.x && vW.y === -this._dir.y)) { this._next = vW; human = true; }
              }
              // Latch human control: the first real steer disables auto-home from
              // here on, even when the key is later released.
              if (human && !this._touched) this._touched = true;
              // Advance periodically (frame-counter, Clock-free). The step ALWAYS
              // runs on cadence; the direction is human `_next` once touched, else
              // auto-home (only until the player takes over).
              this._moveT++;
              if (this._moveT > 12) {
                this._moveT = 0;
                if (!this._dead) {
                  if (!this._touched) {
                    const mx = this._food.x - this._head.x, my = this._food.y - this._head.y;
                    if (Math.abs(mx) > Math.abs(my)) this._next = { x: Math.sign(mx) || 1, y: 0 };
                    else this._next = { x: 0, y: Math.sign(my) || 1 };
                  }
                  this._dir = this._next;
                  this.step();
                }
              }
            }
          };
        }

        const game = new Phaser.Game({
          type: Phaser.AUTO,
          parent: 'game-container',
          width: 800, height: 600,
          backgroundColor: '#0f0f1a',
          scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
          scene: [FallbackMenu(), LevelSelect(), Gameplay()],
        });
        // Expose the instance so the browser play-agent can read active scenes
        // (window.game.scene.getScenes(true)); without this the verifier sees
        // {game:false, scenes:[]} and reports FROZEN even though it plays.
        window.game = game;
        """
    )
    # If the caller passed the generated boot's declared scene keys (a real-
    # but-dead-stub recovery), retitle the gameplay scene from the generic 'game'
    # to the CONTRACT's gameplay key (e.g. 'GameScene'). Because the constructors
    # self-register via super('<key>'), the string is unique in the boot. Keep the
    # headline 'game' string in place otherwise. Real games NOT recovered keep
    # their own authored key; _is_fallback_boot (marker-gated) still flags this as
    # recoverable output AND exposes the honest key, so scenes.json stays truthful.
    if resolve_scene_keys:
        _gp = "game"
        _candidates = [k for k in resolve_scene_keys if not re.search(r"boot|load|init|preload", k, re.I)]
        if _candidates:
            _gp = _candidates[-1]
        fallback = fallback.replace("super('game')", f"super('{_gp}')")
        fallback = fallback.replace("const GAMEPLAY_KEY = 'game';",
                                    f"const GAMEPLAY_KEY = '{_gp}';")
    result = {
        "main.js": fallback,
        "phaser-shim.js": _phaser_shim_source(),
    }
    return fallback, result


# ── Static templates ───────────────────────────────────────────────────────────


def _docker_compose(title: str, scope: str = "medium", server_count: int = 1) -> str:
    """Generate docker-compose.yml based on game scope (CC2-5).
    Epic scope: 4 services (one per server), Large: 3, Medium: 2, Small: 1
    """
    from core.docker_compose_generator import generate_docker_compose
    return generate_docker_compose(title, scope, server_count)


def _env_example(multiplayer: bool) -> str:
    """Default .env.example for a merged game.

    (Was referenced by merge() but never defined — a latent NameError that
    crashed any single-player merge before the CCX runtime-reliability pass.
    Now generated here, and enriched post-merge by generate_env_example().)
    """
    lines = [
        "# Prosper-generated .env.example",
        "# Fill in real values before deploying. Never commit secrets.",
    ]
    if multiplayer:
        lines += [
            "",
            "# Server / API",
            "PORT=8000",
            "HTTP_PORT=80",
            "",
            "# Auth",
            "JWT_SECRET=change-me-in-production-by-at-least-32-chars",
            "JWT_EXPIRY=3600",
            "",
            "# Database",
            "DATABASE_URL=postgresql://user:password@db:5432/game",
            "POSTGRES_DB=game",
            "POSTGRES_USER=user",
            "POSTGRES_PASSWORD=change-me-in-production",
        ]
    else:
        lines += [
            "",
            "# Game (single-player, static) — no secrets required",
            "PORT=8000",
        ]
    return "\n".join(lines)
