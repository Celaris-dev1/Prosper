"""
Unified Conductor Service — wraps the CLI conductor package for web UI
======================================================================
This is the single source of truth for conductor builds.
Both web UI pages (standalone conductor page + game page conductor tab) use this.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import time
import uuid
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

# Tiny static file server used ONLY for headless browser verification of a
# merged Phaser tree. Serves whatever exists under the units root (index.html,
# bundled main.js, phaser-shim.js, assets) with no Flask/FastAPI dependency.
_STATIC_SRV_SCRIPT = r"""
import http.server, sys, os, functools
root, port = sys.argv[1], int(sys.argv[2])
os.chdir(root)
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=root, **k)
    def log_message(self, *a): pass
httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), H)
httpd.serve_forever()
"""

from conductor.cli import (
    _store,
    _registry,
    _workspace,
    _project_root,
    _client,
    cmd_build,
    BuildQueue,
    UnitBuilder,
    Gate,
)
from conductor.models import (
    BuildEvent, ProjectPlan, ProjectSpec, Unit, UnitState, UnitKind,
    UnitBuildResult, ContractRegistry, Contract, ContractKind,
)
from conductor.decomposer import Decomposer
from conductor.queue import BuildQueue
from conductor.builder import UnitBuilder
from conductor.gate import Gate
from conductor.registry import ContractRegistry
from conductor.state import Store
from conductor.models import ProjectSpec, ProjectPlan, Unit, UnitKind, UnitState
from conductor.integrator import build_in_browser_player, Integrator

# Import asset fetcher to register the asset router with game_asset_pipeline
try:
    import conductor.asset_fetcher
except ImportError:
    pass

import argparse


class ConductorService:
    """
    Unified service layer for conductor builds.
    Used by both web UI pages (standalone conductor page + game page conductor tab).
    """

    def __init__(self, workspace: Optional[Path] = None):
        self.workspace = workspace or _workspace()
        self.store = _store()
        self.registry = _registry("")
        self.client = _client()
        # Default project-gate regen target (integration_pass, the entry-point
        # owner). The Godot parse probe overwrites this with the exact unit(s)
        # whose authored script failed to compile.
        self._project_regen_units = ["integration_pass"]
        # Set by _run_post_merge_verification when the browser-play gate
        # fails AND the crash could be attributed to a specific unit (via
        # the esbuild source-boundary comments preserved in the bundled
        # main.js). The project-gate loop checks this right after calling
        # that method and, when set, re-arms just that unit and retries
        # instead of failing the whole build outright — closing the loop
        # that previously only existed for missing-entry-point failures.
        self._play_gate_regen_requested = False
        # Single-flight guard: tracks project ids that currently have a
        # `_full_build` in flight. Multiple /start calls for the SAME
        # deterministic id (md5(title)[:8]) previously each spawned a fresh
        # asyncio task that raced the others — every run wrote AND pruned the
        # same `units/<id>/` dirs, so concurrent runs routinely wiped each
        # other's files (`written: []`) and the build never settled into a
        # mergeable game (root cause of snake/stub fallback). Held in the
        # event-loop thread of this singleton service; asyncio is single-
        # threaded so mutation is safe without a lock.
        self._building: set[str] = set()

    def _retire_stale_units(self, plan) -> None:
        """A rebuild of the same project id decomposes afresh; unit folders
        the new plan no longer has were bundled into the game (f9b5c58c,
        12bf7d38, b3ffd2ac: stale core_loop/main.ts and bare sibling imports
        broke every integration pass). Move them aside and record the plan's
        units so the integration pass catalogs only those."""
        try:
            import json as _json
            import shutil as _shutil
            import time as _time
            root = Path(self.workspace) / "projects" / plan.spec.id / "units"
            if not root.is_dir():
                return
            keep = {u.id for u in plan.units}
            stale = [d for d in root.iterdir() if d.is_dir() and d.name not in keep
                     and not d.name.startswith((".", "_"))]
            if stale:
                dest = root.parent / "_stale_units" / _time.strftime("%Y%m%d-%H%M%S")
                dest.mkdir(parents=True, exist_ok=True)
                for d in stale:
                    _shutil.move(str(d), str(dest / d.name))
                print(f"[conductor] {plan.spec.id}: retired {len(stale)} stale unit folder(s) "
                      f"from an earlier plan: {sorted(d.name for d in stale)}")
            (root / ".plan_units.json").write_text(_json.dumps(sorted(keep)))
        except Exception as e:
            print(f"[conductor] stale-unit cleanup skipped for {plan.spec.id}: {e}")

    async def start_build(self, spec: ProjectSpec, options: Dict[str, Any]) -> str:
        """
        Start a conductor build from a ProjectSpec.

        v1.txt §1.6: decompose now runs AWAITED before this returns, so the
        caller can read the populated plan from the store without a race.
        The heavy LLM unit-generation phase still runs in a background task
        so the route response is not blocked by per-unit chunks (those still
        take 2-5 min/unit and would freeze /status and other endpoints).
        """
        # Single-flight: if a build for this project is already running, don't
        # spawn a second `_full_build` that would race the first over the same
        # `units/<id>/` dirs (each run writes AND prunes, so a concurrent run
        # deletes files the other just wrote -> `written: []` -> no game to
        # merge). Returning the in-flight id immediately lets a repeat /start
        # for the same title simply observe the running build.
        if spec.id in self._building:
            print(f"[conductor] start_build single-flight hit for {spec.id} "
                  f"({spec.title}) — build already in flight, reusing it.")
            return spec.id

        # Claim the id before the awaited decompose: two overlapping /start calls for one title otherwise each decompose a different
        # plan, the later save_plan deletes the earlier plan's unit rows, and that build's units never persist state (UPDATE hits no
        # row), so they stay PENDING and are rebuilt forever.
        self._building.add(spec.id)
        try:
            return await self._start_build_claimed(spec, options)
        except BaseException:
            self._building.discard(spec.id)
            raise

    async def _start_build_claimed(self, spec: ProjectSpec, options: Dict[str, Any]) -> str:
        # Decompose awaited: the plan is small and the LLM call is one shot.
        # This eliminates the /start response race (system_count was always 0
        # because store.get_plan() ran before the background decompose saved).
        # Resume: an interrupted build (server restart, crash) is submitted again with the same title, hence the same id. Re-decomposing
        # produced a different plan (23 units became 29) and retired the finished units' folders. When the stored plan has approved units
        # and others unfinished, keep the plan and the approved units and rebuild only the rest. PROSPER_AUTO_RESUME=0 turns this off.
        plan, _approved = None, set()
        if os.getenv("PROSPER_AUTO_RESUME", "1") != "0":
            try:
                _old = self.store.get_plan(spec.id)
                _st = self.store.all_unit_states(spec.id) if _old and _old.units else {}
                _ok = {u.id for u in (_old.units if _old else []) if _st.get(u.id) == UnitState.APPROVED}
                _passed = False
                if _old and _old.units and _ok and len(_ok) == len(_old.units):
                    # every unit approved: the build is finished only if its last play-gate verdict was playable; a failed or
                    # interrupted gate resumes (the gate re-runs on the kept units, with the quick fix and Jules available)
                    try:
                        with self.store._conn() as _c:
                            _row = _c.execute("SELECT payload FROM events WHERE project_id=? AND kind='browser.play' "
                                              "ORDER BY id DESC LIMIT 1", (spec.id,)).fetchone()
                        _passed = bool(_row) and json.loads(_row[0]).get("verdict") == "playable"
                    except Exception:
                        _passed = True
                # a from-scratch build that never reached playable is not worth resuming when a template now fits the brief
                # (templates and the nearest-template fallback are newer than many stored plans): the template path runs instead
                _tmpl = False
                if _old and _old.units and not _passed:
                    try:
                        from conductor import template_build as _tb
                        _txt = f"{spec.title}  {getattr(spec, 'one_liner', '') or ''} {spec.description}"
                        _tmpl = _tb.enabled() and _tb.engine_for(spec.platform or "", spec.genre or "", _txt) == "threejs"
                    except Exception:
                        _tmpl = False
                if _tmpl:
                    print(f"[conductor] {spec.id}: stored build never played; trying the template path before resuming it")
                elif _old and _old.units and _ok and (len(_ok) < len(_old.units) or not _passed):
                    plan, _approved = _old, _ok
                    print(f"[conductor] {spec.id}: resuming interrupted build, keeping {len(_ok)}/{len(_old.units)} approved unit(s)")
            except Exception as _res_e:
                print(f"[conductor] resume check skipped: {_res_e}")
        if plan is None:
            # template-first: a brief that maps to a gated template is built from it (knobs filled from the brief); a miss or a
            # failed gate falls through to the normal decompose-and-build path below
            from conductor import template_build
            if template_build.enabled():
                try:
                    _tv = await asyncio.to_thread(template_build.build, spec, self.workspace, self.store)
                except Exception as _tf_e:
                    _tv = None
                    print(f"[conductor] template-first skipped: {_tf_e}")
                if _tv:
                    self.store.save_plan(ProjectPlan(spec=spec, units=[], rationale="template-first"))
                    self._building.discard(spec.id)
                    return spec.id
        if plan is None:
            # a planning call that never answers held the single-flight claim for good and left the caller waiting (Final 3D 03, 15 min
            # with no event); give up after a bound so the claim is released and the caller can submit again
            try:
                plan = await asyncio.wait_for(self._decompose(spec), timeout=float(os.getenv("PROSPER_DECOMPOSE_TIMEOUT_S", "420")))
            except asyncio.TimeoutError:
                raise RuntimeError(f"decompose timed out for {spec.id} ({spec.title}); resubmit")
            self.store.save_plan(plan)
            self._retire_stale_units(plan)
        for unit in plan.units:
            if unit.id not in _approved:
                self.store.set_unit_state(spec.id, unit.id, UnitState.PENDING)
        self.store.append_event(BuildEvent(
            project_id=spec.id,
            unit_id=None,
            kind="build.started",
            payload={"title": spec.title, "unit_count": len(plan.units)},
        ))

        async def _full_build():
            # idempotent: mark in-flight, run, then clear even on error.
            self._building.add(spec.id)
            try:
                await self._run_build(plan, options)
            except Exception as _build_e:
                # A hanging/silent background build used to vanish with no trace
                # (asyncio.create_task holds no strong ref; an unhandled raise
                # in _decompose died unlogged and left the single-flight guard
                # permanently set, so all later /start calls for this id hit
                # "single-flight hit" forever). Surface it.
                import traceback as _tb
                print(f"[conductor] ❌ Background build for {spec.id} ({spec.title}) "
                      f"raised {type(_build_e).__name__}: {_build_e}")
                _tb.print_exc()
                self.store.append_event(BuildEvent(
                    project_id=spec.id,
                    unit_id=None,
                    kind="build.failed",
                    payload={"error": f"{type(_build_e).__name__}: {_build_e}",
                             "stage": "decompose_or_build"},
                ))
            finally:
                self._building.discard(spec.id)
                self._build_failures = getattr(self, "_build_failures", {})
                self._build_failures[spec.id] = self._build_failures.get(spec.id, 0)

        # Fire the full build in the background and return the job_id now.
        # Hold a strong reference: asyncio.create_task's returned Task is only
        # kept alive while referenced — if GC runs and drops it mid-decompose,
        # the background build silently dies (seen as 404 "Project not found"
        # with no log). Keep it on the service so the task lives to completion
        # and its exception surfaces in _full_build's handler.
        self._background_tasks = getattr(self, "_background_tasks", set())
        _task = asyncio.create_task(_full_build())
        self._background_tasks.add(_task)
        _task.add_done_callback(self._background_tasks.discard)
        return spec.id

    async def _decompose(self, spec: ProjectSpec) -> ProjectPlan:
        """Run the decomposer to create a plan."""
        # Use GameDecomposer for game projects (has platform_layer support)
        from conductor.decomposer import GameDecomposer
        from conductor.models import UnitKind
        from conductor.quality.platform_validator import resolve_platform, _PLATFORM_NORMALIZE

        # Quality Layer 1: resolve platform from spec OR the user's description.
        # Previously an empty spec.platform silently defaulted to godot+gdscript
        # even when the description said "Phaser 3 + JavaScript" — the root cause
        # of wrong-platform builds like 8f1a5d76. Detect-from-description fixes it.
        user_text = f"{spec.title} {spec.one_liner or ''} {spec.description}"
        resolved_platform, platform_warnings = resolve_platform(spec.platform, user_text)
        if platform_warnings:
            for w in platform_warnings:
                print(f"[conductor] ⚠️  Platform validation: {w}")

        # No engine named anywhere: leave it empty and let the routing below choose (Phaser for 2D, the default 3D
        # engine for 3D). It used to become Godot here, which made every unnamed 3D request a Godot build.
        platform = resolved_platform or _PLATFORM_NORMALIZE.get(spec.platform or "", spec.platform or "")
        # Normalize "phaser+js" -> "phaser", "godot+gdscript" -> "godot"
        platform = _PLATFORM_NORMALIZE.get(platform, platform) or ""

        # Engine routing: Phaser builds 2D, three.js builds 3D. A 2D request that names a 3D engine is
        # redirected, and a 3D request with no engine (or Phaser) goes to the default 3D engine.
        from conductor import platform_routing as _route
        platform, _route_why = _route.route_platform(platform, spec.genre, user_text)
        if _route_why:
            print(f"[conductor] 🧭 Engine routing → {platform}: {_route_why}")
        if platform in _route.ENGINES_3D:
            from conductor.game_families import family_of_3d as _fam3d
            print(f"[conductor] 🧭 {platform} 3D family: {_fam3d(spec.genre, user_text)}; "
                  f"shape: {_route.build_shape(platform, user_text)}")

        game_decomposer = GameDecomposer()
        result = await game_decomposer.decompose(
            title=spec.title,
            description=spec.description,
            platform=platform,
            genre=spec.genre or "platformer",
            multiplayer=spec.multiplayer,
            max_players=spec.max_players,
            extra_systems=spec.constraints,
        )
        # decompose() now returns (systems, frontend_plan); tolerate the old
        # list-only shape during rollout.
        if isinstance(result, tuple):
            systems, frontend_plan = result
        else:
            systems, frontend_plan = result, {}

        # Convert GameSystemUnit to Unit
        units = [s.to_unit() for s in systems]

        # Set domain and platform on all units
        for unit in units:
            unit.platform = platform
            unit.genre = spec.genre or "platformer"
            unit.multiplayer = spec.multiplayer

        # Create contracts unit if not present
        if not units or units[0].kind != UnitKind.CONTRACTS:
            # Create a contracts unit
            contracts_unit = Unit(
                id="contracts",
                title="Contracts & Security Schema",
                kind=UnitKind.CONTRACTS,
                summary="Defines the OpenAPI spec for all endpoints, JSON schemas for all request/response bodies, SQL DDL for all tables, and security.schema.json with JWT auth model, rate limits, and RBAC roles.",
                deliverables=["openapi.yaml", "schemas/*.json", "ddl.sql", "security.schema.json"],
                depends_on=[],
                contracts_in=[],
                contracts_out=["openapi.yaml", "schemas/*.json", "ddl.sql", "security.schema.json"],
                estimated_endpoints=0,
                estimated_files=10,
                notes="Threats: auth-bypass, XSS, CSRF, SQLi mitigated by JWT+RBAC, sanitisation, rate limiting, CSP",
                platform=platform,
                genre=spec.genre or "platformer",
                multiplayer=spec.multiplayer,
            )
            units.insert(0, contracts_unit)

        plan = ProjectPlan(
            spec=spec, units=units,
            rationale="Game decomposition via GameDecomposer",
            security_model="JWT auth with RBAC, rate limiting, input sanitisation",
            frontend_plan=frontend_plan,
        )
        plan.topo_order()
        return plan

    async def _run_build(self, plan: ProjectPlan, options: Dict[str, Any]):
        """Run the build queue."""
        from core.llm import CURRENT_BUILD
        CURRENT_BUILD.set(plan.spec.id)      # every LLM call this build makes (and the tasks it spawns) is tagged with it in the usage log
        registry = ContractRegistry(self.workspace / "projects" / plan.spec.id / "contracts")
        # three.js builds the model writes: the hero objects are modelled first, each by a call of its own that is shown its
        # render and may fix it (conductor/model_shop). The units are then told what exists. Best effort; a miss changes nothing.
        try:
            from conductor import model_shop
            if model_shop.enabled() and any("three" in (u.platform or "").lower() for u in plan.units):
                _brief = f"{plan.spec.title}. {plan.spec.description}"
                _man = await asyncio.to_thread(model_shop.run, _brief, self.workspace / "projects" / plan.spec.id)
                if _man:
                    _names = [m["name"] for m in _man.get("models") or []]
                    print(f"[conductor] model shop: {len(_names)} model(s) for {plan.spec.id}: {', '.join(_names)}")
                    self.store.append_event(BuildEvent(project_id=plan.spec.id, unit_id=None, kind="models.made", payload={
                        "models": [{k: m.get(k) for k in ("name", "role", "score", "revised", "meshes")} for m in _man.get("models") or []],
                        "palette": _man.get("palette")}))
        except Exception as _ms_e:
            print(f"[conductor] model shop skipped: {_ms_e}")
        builder = UnitBuilder(client=self.client)
        gate = Gate(interactive=False)
        queue = BuildQueue(
            plan=plan,
            store=self.store,
            registry=registry,
            builder=builder,
            gate=gate,
            workspace_root=self.workspace,
        )

        def on_event(ev: BuildEvent):
            pass  # Events are already recorded by store

        # Quality Layer 1.5 regen budget: a project that MERGES but is missing
        # its entry points (project.godot/main.gd/Main.tscn) is not a runnable
        # game. Always-regen integration_pass (the entry-point owner) rather than
        # ship a dead folder, bounded like the per-unit dead-stub cap.
        _ep_regen_cap = int(os.getenv("PROSPER_ENTRY_POINT_REGEN_CAP", "12"))
        _ep_regen_rounds = 0
        # Same idea, for a browser-play-gate failure that was ATTRIBUTED to
        # a specific unit (see _attribute_play_failure_to_unit): re-arm and
        # retry rather than fail outright. Kept much smaller than the entry-
        # point cap — each round here is a full merge + real headless-browser
        # boot, not just a completeness scan, so it's a genuinely expensive
        # retry and a wrong attribution should fail fast rather than churn.
        _play_gate_regen_cap = int(os.getenv("PROSPER_PLAY_GATE_REGEN_CAP", "3"))
        _play_gate_regen_rounds = 0
        _blocker_repeat_cap = int(os.getenv("PROSPER_BLOCKER_REPEAT_CAP", "3"))
        _stuck_cap = int(os.getenv("PROSPER_STUCK_UNIT_REGEN_CAP", "3"))
        _stuck_rounds = 0
        _blocker_repeats = 0
        _last_blockers: tuple = ()
        while True:
            # Run the build queue — the pipeline builds every unit it decomposed.
            # No max_units cap: the unit graph itself decides the scope.
            # NOTE: no on_event here — _build_one's emit() already persists every
            # event to the store. Passing an append here duplicated every write
            # (each event appeared twice in the events table).
            results = await queue.drive(
                parallel=True,
            )

            # Promote Godot entry points flat to the archive root BEFORE the
            # project-scope completeness gate runs. The gate (with the flat-root
            # validator fix) now requires project.godot/main.gd/Main.tscn as
            # DIRECT children of units/ — Godot boots from res:// root, so a
            # nested units/integration_pass/project.godot is not a runnable game.
            # integration_pass synthesizes these into its own unit dir during the
            # build; promotion lifts them to the runnable root so the gate can
            # (a) see a real runnable archive and (b) regen only on a genuinely
            # missing root, not a nested orphan. Non-Godot platforms are no-ops.
            root_units_dir = self.workspace / "projects" / plan.spec.id / "units"
            try:
                _plat = (plan.spec.platform or "phaser+js").lower()
                if root_units_dir.is_dir() and root_units_dir.exists():
                    self._promote_godot_root(plan.spec.id, root_units_dir, _plat)
            except Exception as _pro:
                print(f"[conductor] ⚠️  pre-gate Godot root promotion skipped: {_pro}")

            # Record completion
            self.store.append_event(BuildEvent(
                project_id=plan.spec.id,
                unit_id=None,
                kind="build.completed",
                payload={"results": len(results), "failed": sum(1 for r in results if r.state.value == "failed")},
            ))

            # ── Quality Layer 1.5: project-scope completeness check ─────────
            # Per-unit, the builder checks placeholders. Here, post-merge, we check
            # the FULL integrated tree: entry points + critical functions + no
            # placeholders. A build that merged but is missing its entry point is
            # not a deliverable game.
            verdict = await self._check_project_completeness(plan)
            # None = not judged (half-built tree / non-runnable platform or asset
            # project) → proceed to post-merge. True = runnable. False = missing
            # entry points on a runnable platform → always-regen integration_pass
            # so the build converges on a playable project, bounded by the cap.
            if verdict is False:
                _ep_regen_rounds += 1
                if _ep_regen_rounds > _ep_regen_cap:
                    print(f"[conductor] ❌ Project {plan.spec.id}: still failing "
                          f"gate after {_ep_regen_cap} regen rounds. "
                          f"Refusing to ship a non-runnable game.")
                    if await self._rescue(plan, f"still not runnable after {_ep_regen_cap} regen rounds (missing entry points)"):
                        return True
                    self.store.append_event(BuildEvent(
                        project_id=plan.spec.id, unit_id=None,
                        kind="build.failed",
                        payload={"error": f"Gate failure after {_ep_regen_cap} "
                                          f"regen rounds — build is not runnable."},
                    ))
                    return False
                # Re-arm the gate's recorded targets (the unit(s) that actually
                # own the defect — entry-point owner integration_pass when the
                # project is missing entry points, or the specific script-owner
                # unit(s) flagged by the Godot parse probe) and re-run the queue;
                # drive() rebuilds only those. IMPORTANT: clear the re-armed
                # unit's cached verification record FIRST, else the unchanged
                # on-disk content hits the verification cache and re-approves
                # the stale bad output without ever re-running the LLM (defeats
                # always-regen — the fix here).
                _regen_units = list(getattr(self, "_project_regen_units", None) or ["integration_pass"])
                # A regen target cannot rebuild while one of its ancestors is
                # failed/blocked/rejected: drive() skips it and the gate fails
                # identically every round (seen: 12 rounds re-arming
                # integration_pass behind a parked asset_system). Re-arm those
                # blocking ancestors too, and stop early when the same blocker
                # set comes back round after round.
                _blockers = self._blocking_ancestors(plan, _regen_units)
                if _blockers:
                    _sig = tuple(sorted(_blockers))
                    _blocker_repeats = _blocker_repeats + 1 if _sig == _last_blockers else 1
                    _last_blockers = _sig
                    if _blocker_repeats > _blocker_repeat_cap:
                        print(f"[conductor] ❌ Project {plan.spec.id}: ancestors "
                              f"{', '.join(_sig)} still failing after "
                              f"{_blocker_repeat_cap} re-arms — stopping regen.")
                        self.store.append_event(BuildEvent(
                            project_id=plan.spec.id, unit_id=None, kind="build.failed",
                            payload={"error": f"Blocking units never converged: {', '.join(_sig)}"},
                        ))
                        return False
                    print(f"[conductor] ⛓️  re-arming blocking ancestor(s) "
                          f"{', '.join(_sig)} with {', '.join(_regen_units)}")
                    _regen_units = list(_sig) + [u for u in _regen_units if u not in _sig]
                for _ru in _regen_units:
                    from conductor.verification_record import clear_verification_records
                    _cleared = clear_verification_records(_ru)
                    self.store.set_unit_state(plan.spec.id, _ru, UnitState.PENDING)
                    # Delete the re-armed unit's stale on-disk output. Regens
                    # rewrite files, but earlier rounds leave orphans (e.g. a
                    # nested scripts/scripts/ dir or renamed files) that the
                    # Godot parse probe still walks — the gate then "fails" on
                    # code the LLM already fixed. Clearing the unit dir makes
                    # the probe judge only the fresh generation.
                    _unit_dir = self.workspace / "projects" / plan.spec.id / "units" / _ru
                    if _unit_dir.is_dir():
                        import shutil
                        shutil.rmtree(_unit_dir, ignore_errors=True)
                # Also clear the merged WIRING OUTPUT from the previous gate
                # run (top-level flat-packed scripts/, promoted scenes/, and
                # the rendered root files). Without this, each regen round
                # judges a chimera: leftover flat-packs (misread by
                # derive_manifest as a pseudo-unit named "scripts") mixed
                # with freshly regenerating unit dirs — the gate verdict then
                # depends on which round's files happen to be on disk, and
                # the loop can fail forever on a tree that would wire fine.
                _units_root = self.workspace / "projects" / plan.spec.id / "units"
                if _units_root.is_dir():
                    import shutil
                    for _stale in (
                        _units_root / "scripts",
                        _units_root / "scenes",
                        _units_root / "Main.tscn",
                        _units_root / "main.gd",
                        _units_root / "game_root.gd",
                    ):
                        if _stale.is_dir():
                            shutil.rmtree(_stale, ignore_errors=True)
                        elif _stale.exists():
                            _stale.unlink(missing_ok=True)
                    if _cleared:
                        print(f"[conductor] 🧹 cleared {_cleared} cached record(s) for {_ru} to force regen")
                print(f"[conductor] 🔄 Project {plan.spec.id}: gate failure "
                      f"(regen {_ep_regen_rounds}/{_ep_regen_cap}) — re-arming "
                      f"{', '.join(_regen_units)} and re-running the queue.")
                continue

            # ── Post-merge L3/L4 verification (CCX Pass 3 Task 1) ──────────
            # L1/L2 run per-unit during the build. L3 (cross-service boot/probes)
            # and L4 (semantic quorum) run here on the integrated output, after all
            # units are built and approved. Hard gate for tier>=2 (L3) / tier>=3 (L4),
            # advisory for lower tiers. Records are persisted per-unit for evidence.
            # §1.1: the verdict now actually gates the build. A failed/blocked
            # post-merge verification propagates to the caller.
            ok = await self._run_post_merge_verification(plan)
            if ok in (False, None) and getattr(self, "_play_gate_regen_requested", False):
                # The play gate failed but attributed the crash to a specific
                # unit (see _attribute_play_failure_to_unit) — retry instead
                # of failing outright, same shape as the entry-point regen
                # loop above: clear that unit's cached verification so the
                # unchanged on-disk output can't hit the cache and get
                # silently re-approved, drop its stale files, and re-run the
                # queue so drive() rebuilds just that unit with the regen
                # evidence (the crash detail + stack trace) embedded in its
                # next prompt.
                self._play_gate_regen_requested = False
                _play_gate_regen_rounds += 1
                if _play_gate_regen_rounds > _play_gate_regen_cap:
                    print(f"[conductor] ❌ Project {plan.spec.id}: still failing the "
                          f"play gate after {_play_gate_regen_cap} attributed regen "
                          f"round(s). Refusing to loop further — shipping the failure.")
                    return False
                _regen_units = list(getattr(self, "_project_regen_units", None) or [])
                for _ru in _regen_units:
                    from conductor.verification_record import clear_verification_records
                    _cleared = clear_verification_records(_ru)
                    self.store.set_unit_state(plan.spec.id, _ru, UnitState.PENDING)
                    _unit_dir = self.workspace / "projects" / plan.spec.id / "units" / _ru
                    if _unit_dir.is_dir():
                        import shutil
                        shutil.rmtree(_unit_dir, ignore_errors=True)
                    if _cleared:
                        print(f"[conductor] 🧹 cleared {_cleared} cached record(s) for {_ru} to force regen")
                print(f"[conductor] 🔄 Project {plan.spec.id}: play-gate crash attributed "
                      f"to {', '.join(_regen_units)} "
                      f"(round {_play_gate_regen_rounds}/{_play_gate_regen_cap}) — "
                      f"re-arming it and re-running the queue.")
                continue
            if ok is None:
                # "Not judged" because units never got approved (a unit parked
                # after its patch budget, holding its whole subtree PENDING).
                # This used to return True: a half-built project reported as
                # a success with no regen at all. Re-arm the stuck units with
                # their persisted regen evidence (bounded), then fail honestly.
                _stuck = self._stuck_units(plan)
                if _stuck:
                    _stuck_rounds += 1
                    if _stuck_rounds > _stuck_cap:
                        print(f"[conductor] ❌ Project {plan.spec.id}: units "
                              f"{', '.join(_stuck)} still not approved after "
                              f"{_stuck_cap} re-arm round(s).")
                        if await self._rescue(plan, f"units {', '.join(_stuck)} were never approved; the rest of the game was built"):
                            return True
                        self.store.append_event(BuildEvent(
                            project_id=plan.spec.id, unit_id=None, kind="build.failed",
                            payload={"error": f"Units never approved: {', '.join(_stuck)}"},
                        ))
                        return False
                    for _ru in _stuck:
                        from conductor.verification_record import clear_verification_records
                        clear_verification_records(_ru)
                        self.store.set_unit_state(plan.spec.id, _ru, UnitState.PENDING)
                        _unit_dir = self.workspace / "projects" / plan.spec.id / "units" / _ru
                        if _unit_dir.is_dir():
                            import shutil
                            shutil.rmtree(_unit_dir, ignore_errors=True)
                    print(f"[conductor] 🔄 Project {plan.spec.id}: re-arming stuck "
                          f"unit(s) {', '.join(_stuck)} "
                          f"(round {_stuck_rounds}/{_stuck_cap}) with regen evidence.")
                    continue
            return True if ok is None else ok

    def _stuck_units(self, plan: ProjectPlan) -> list:
        """Units parked/failed/blocked (not merely pending behind them)."""
        stuck_states = {"awaiting_review", "failed", "blocked", "rejected"}
        out = []
        for u in getattr(plan, "units", None) or []:
            try:
                st = self.store.get_unit_state(plan.spec.id, u.id)
            except Exception:
                continue
            if getattr(st, "value", st) in stuck_states:
                out.append(u.id)
        return out

    def _find_backend_service(service_trees: Dict, units_dir: Path) -> Optional[str]:
        """Return the id of a backend unit that contains a FastAPI app (app.py/main.py)
        if any, else None — without raising on a missing/unreadable tree."""
        try:
            if units_dir and units_dir.is_dir():
                for name in sorted(service_trees):
                    files = service_trees.get(name, {})
                    if any(
                        os.path.basename(f) in ("app.py", "main.py")
                        and not "__pycache__" in f
                        for f in files
                    ):
                        return name
        except Exception:
            return None
        return None

    def _blocking_ancestors(self, plan: ProjectPlan, targets: list) -> list:
        """Transitive dependencies of `targets` that are failed/blocked/rejected."""
        by_id = {u.id: u for u in getattr(plan, "units", None) or []}
        bad = {UnitState.FAILED, UnitState.BLOCKED, UnitState.REJECTED}
        seen, out, stack = set(), [], list(targets)
        while stack:
            uid = stack.pop()
            for dep in getattr(by_id.get(uid), "depends_on", None) or []:
                if dep in seen:
                    continue
                seen.add(dep)
                stack.append(dep)
                try:
                    st = self.store.get_unit_state(plan.spec.id, dep)
                except Exception:
                    st = None
                if st in bad or getattr(st, "value", None) in {b.value for b in bad}:
                    out.append(dep)
        # A parked (AWAITING_REVIEW) ancestor blocks too when a PENDING unit
        # waits on it: a1bceab2 parked core_gameplay, five units sat pending
        # behind it, and 12 rounds re-armed only integration_pass.
        def _state(uid):
            try:
                st = self.store.get_unit_state(plan.spec.id, uid)
            except Exception:
                return None
            return getattr(st, "value", st)
        waiting = [u for u in seen | set(targets) if _state(u) == "pending"]
        for uid in sorted(seen):
            if uid in out or _state(uid) != "awaiting_review":
                continue
            if any(uid in (getattr(by_id.get(w), "depends_on", None) or []) for w in waiting
                   if w != "integration_pass"):
                out.append(uid)
        return out

    def _persist_regen_evidence(self, pid: str, evidence: dict) -> None:
        """Persist post-merge failure evidence (L3/L4 verdict or browser play
        verdict + transcript) so a targeted re-queue of the offending unit can
        embed the EXACT failure into regeneration (quality repair loop, #7).

        Written to <project>/regen-evidence.json; the builder surfaces it into
        the next build prompt for units that are replayed. Does no hard I/O
        fail — evidence capture must never take down the gate itself.
        """
        import json as _json
        try:
            root = self.workspace / "projects" / pid
            root.mkdir(parents=True, exist_ok=True)
            path = root / "regen-evidence.json"
            merged = {}
            try:
                if path.exists():
                    merged = _json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                merged = {}
            latest = dict(evidence)
            merged["latest"] = latest
            merged["history"] = (merged.get("history") or [])[-9:] + [latest]
            path.write_text(_json.dumps(merged, indent=2), encoding="utf-8")
        except Exception as _e:
            print(f"[conductor] regen-evidence persist skipped (non-blocking): {_e}")

    def _attribute_play_failure_to_unit(
        self, units_dir, console_errors: Optional[list], known_units: set,
    ) -> Optional[str]:
        """Best-effort: given the browser-play gate's console_errors (a list
        of strings, the first PAGEERROR entry carrying a JS stack trace once
        scripts/verify-play.cjs forwards err.stack), find which UNIT actually
        threw.

        esbuild's bundler writes a `// <tmp-path>/<unit>/<file>.ts` source-
        boundary comment immediately before each module it inlines into
        main.js — the same breadcrumb this session's manual tracing relied
        on repeatedly (e.g. "this.level.generate is not a function" ->
        `// .../level_system/GameScene.ts`). Walking backward from the
        crashing line number to the nearest such comment recovers the exact
        offending unit automatically, closing the loop that previously
        required a human to read the stack trace and grep the merged bundle
        by hand.

        Returns None (never guesses) if no stack trace, no line number, no
        matching comment, or the matched name isn't a real unit in this
        project — a wrong regen target is worse than none.
        """
        if not console_errors:
            return None
        try:
            main_js = Path(units_dir) / "main.js"
            if not main_js.is_file():
                return None
            lines = main_js.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception:
            return None
        _frame_re = re.compile(r"main\.js:(\d+):\d+")
        # A path SEGMENT match, not a positional guess: the source comment's
        # temp-build-dir prefix ('../../../../../tmp/tmpXXXXXXXX/<unit>/...')
        # has an arbitrary depth AND its own random tempdir name that's just
        # as alphanumeric-looking as a real unit id — a regex trying to grab
        # "the segment right after the dots" picks the tempdir name instead
        # (caught by testing this against a real bundle before trusting it).
        # Checking every segment against the REAL known unit set sidesteps
        # the ambiguity entirely.
        _comment_re = re.compile(r"^//\s+(\S+\.(?:ts|tsx|js|jsx|mjs))\s*$")
        for entry in console_errors:
            # The generated integration GameScene catches glue/system errors
            # and logs them ([game] / [systems]) with the full stack; a80199bd's
            # crash in level_system's EntityFactory was blamed on the glue
            # because only uncaught PAGEERRORs were read.
            if not isinstance(entry, str) or not (
                    "PAGEERROR" in entry or re.match(r"\[(game|systems)\]", entry)):
                continue
            m = _frame_re.search(entry)
            if not m:
                continue
            line_no = int(m.group(1))
            if line_no < 1 or line_no > len(lines):
                continue
            for i in range(min(line_no, len(lines)) - 1, -1, -1):
                cm = _comment_re.match(lines[i].strip())
                if not cm:
                    continue
                for seg in cm.group(1).split("/"):
                    if seg in known_units:
                        return seg
                break  # matched a boundary comment but no known-unit segment; stop
            # Found a stack frame but no attributable comment above it —
            # don't keep scanning other error entries for a weaker match.
            return None
        return None

    async def _crystallize_build_success(
        self,
        plan: "ProjectPlan",
        play_v: Optional[dict],
        l3l4_ok: Optional[bool],
    ) -> None:
        """
        bugs.txt SPECIAL SECTION 1 fix A: capture skill from a SUCCESSFUL build.

        When a build passes the browser-play gate (verdict PLAYABLE) and the
        post-merge L3/L4 verification, crystallize what worked (genre, platform,
        scene keys, services, playability evidence) into semantic memory tagged
        `topic:<genre>` / `topic:<platform>` / `topic:build-success`, so the
        next build's prompt assembly (builder.py retrieve_learned_context,
        fix B) retrieves it and reuse flows forward. This is the missing
        "gets better with experience" loop: verification events previously
        went to the DB only and never became learned knowledge.

        Deterministic summary (no LLM call, no network) — skill capture must
        never block or slow the build tail. Never raises.
        """
        pid = plan.spec.id
        try:
            # A merged tree whose integration unit imports none of the gameplay units boots a unit's demo scene, which can
            # pass the play gate (Racer 227fdaa9: a 10 KB enemy_ai demo, no track or car). That is not a success to learn from.
            try:
                from conductor import ts_check as _tsc
                _units = Path(self.workspace) / "projects" / pid / "units"
                _ids = {u.id for u in plan.units}
                if "integration_pass" in _ids and (plan.spec.platform or "").lower().startswith("three"):
                    _un = {u: d for u, d in _tsc.unwired_units(_units, "integration_pass").items() if u in _ids}
                    if _un:
                        print(f"[conductor] build-success NOT crystallized for {pid}: integration_pass imports none of {sorted(_un)[:6]}")
                        return
            except Exception as _uw_e:
                print(f"[conductor] unwired check before crystallizing skipped: {_uw_e}")
            # A reviewer who played the build and found it broken (an error string on screen, nothing drawn, the
            # player off screen) has told us this is not a success to learn from, whatever the boot gate said.
            _jr = (play_v or {}).get("judge") or {}
            if _jr.get("measured") and _jr.get("works") is False:
                print(f"[conductor] build-success NOT crystallized for {pid}: the quality review says it does not work")
                return
            import time as _time
            platform = (plan.spec.platform or "phaser+js").split("+")[0].strip().lower()
            genre = (plan.spec.genre or "unknown").strip().lower()
            unit_ids = [u.id for u in plan.units]
            scenes = []
            if play_v:
                # The browser-play gate records the booted scenes under
                # "scene_keys" (see the verdict assembly below); "scenes" /
                # "reached_scenes" never exist, which left every crystal at
                # "scenes: (n/a)".
                scenes = list(play_v.get("scene_keys") or play_v.get("scenes")
                              or play_v.get("reached_scenes") or [])[:10]
            title = f"build-success:{plan.spec.title[:60]}"
            lines = [
                f"# Build Success — {plan.spec.title}",
                "",
                f"- **platform**: {platform}",
                f"- **genre**: {genre}",
                f"- **units ({len(unit_ids)})**: {', '.join(unit_ids[:12])}",
                f"- **scenes (browser gate reached)**: {', '.join(map(str, scenes)) or '(n/a)'}",
                f"- **verdict**: PLAYABLE (browser gate)",
                f"- **post-merge L3/L4**: {'PASS' if l3l4_ok is not False else str(l3l4_ok)}",
                f"- **what worked**: the decomposer's unit split + scene-DAG for "
                f"{genre} on {platform} produced a tree whose merged boot reached "
                "gameplay in the headless browser gate with input binding, "
                "frame-driven motion, and a game-over/restart path.",
                f"- **reuse**: prefer this unit split and scene set for future "
                f"{genre}/{platform} builds; scenes that booted cleanly here are "
                "proven keys.",
                f"- **captured_at**: {_time.strftime('%Y-%m-%dT%H:%M:%SZ', _time.gmtime())}",
                f"- **project_id**: {pid}",
            ]
            # Embed the REAL boot code (entry point + boot module + unit
            # skeleton) so the crystal is a reusable template, not just a
            # metadata summary. Future builds of the same platform/genre get
            # the proven file shapes — import-map/phaser-shim boot for browser
            # builds, project.godot entry for Godot — instead of re-inventing
            # them. Bounded: entry point + first boot/module file, 4000 chars
            # each, at most 3 files, and never secrets/.env.
            try:
                _ws = getattr(self, "workspace", None)
                _units_dir = _ws / "projects" / pid / "units" if _ws else None
                if _units_dir and _units_dir.exists():
                    _boot_picks = []
                    _entry = None
                    if platform in ("phaser", "threejs", "babylonjs", "javascript"):
                        _entry = _units_dir / "index.html"
                    elif platform == "godot":
                        _entry = _units_dir / "project.godot"
                    if _entry and _entry.exists():
                        _boot_picks.append(_entry)
                    # boot/module files at the merged root (main.ts/js, boot.js,
                    # scenes/*.js) — the shapes the browser gate actually passed.
                    for _pat in ("main.*", "boot.*", "scenes/*.js", "src/main.*"):
                        _boot_picks.extend(sorted(_units_dir.glob(_pat))[:1])
                    _shown = 0
                    for _bp in _boot_picks[:3]:
                        try:
                            if _bp.is_dir():
                                continue
                            _body = _bp.read_text(encoding="utf-8", errors="replace")[:4000]
                            if not _body.strip():
                                continue
                            lines += [
                                "",
                                f"## Boot file: `{_bp.name}` (proven shape — reuse this structure)",
                                "```",
                                _body,
                                "```",
                            ]
                            _shown += 1
                        except Exception:
                            continue
            except Exception as _be:
                print(f"[conductor] boot-embedding in crystal skipped: {_be}")
            crystal_md = "\n".join(lines)

            tags = [f"topic:{genre}", f"topic:{platform}", "topic:build-success"]

            # Persist through the app's memory layers when the API server is
            # up (the conductor runs in-process with it). Fall back to a
            # direct SemanticMemory write so CLI/standalone runs still capture.
            app_state = None
            try:
                import main as _main
                app_state = getattr(getattr(_main, "app", None), "state", None)
            except Exception:
                app_state = None

            stored_via = None
            if app_state is not None and hasattr(app_state, "semantic"):
                from core.crystallizer import crystallize_and_index
                await crystallize_and_index(
                    app_state,
                    title=title,
                    sources=[{"url": f"prosper://builds/{pid}", "title": title,
                              "content": crystal_md}],
                    tags=tags,
                    custom_markdown=crystal_md,
                    extra_meta={"source": "build-success", "project_id": pid,
                                "platform": platform, "genre": genre},
                )
                stored_via = "app_state"
            else:
                # Standalone path: write to the vector store directly.
                from memory.semantic import SemanticMemory
                semantic = SemanticMemory()
                import uuid as _uuid
                crystal_id = _uuid.uuid4().hex[:12]
                await semantic.add(crystal_md, metadata={
                    "crystal_id": crystal_id,
                    "title": title,
                    "tags": tags,
                    "source": "build-success",
                    "project_id": pid,
                })
                await semantic.flush()
                stored_via = "standalone"

            print(f"[conductor] 🧠 build-success crystallized for {pid} "
                  f"({platform}/{genre}, {stored_via}) — available to future build prompts")
        except Exception as _e:
            print(f"[conductor] build-success crystallization skipped (non-blocking): {_e}")

        # The crystal above is a summary; also snapshot the whole playable game
        # as a scale-aware template skill (registry + on-disk files) that
        # builder.build_skill_context feeds back into future builds.
        try:
            from conductor.build_skills import save_build_skill
            _ws = getattr(self, "workspace", None)
            if _ws is not None:
                save_build_skill(plan, Path(_ws) / "projects" / pid / "units",
                                 play_verdict=play_v)
        except Exception as _se:
            print(f"[conductor] build skill save skipped (non-blocking): {_se}")

    async def _check_project_completeness(self, plan: ProjectPlan) -> Optional[bool]:
        """
        Quality Layer 1.5, project scope: validate the MERGED game tree post-build.

        Runs after all units build (Queue.drive) and before L3/L4. Checks:
          - entry points exist (index.html/main.js for phaser, project.godot for godot)
          - no placeholder code across the whole tree
          - critical Phaser/Godot functions exist

        This is the same completeness validator used per-unit, but at PROJECT
        scope where the entry point genuinely lives (produced by integration_pass).

        Returns a verdict that now GATES the build:
          True   — the project is runnable (entry points + no blocking issues).
          False  — a runnable-platform project failed the gate (missing entry
                   points or an authored-code parse defect in a Godot script);
                   the caller must regenerate the unit(s) self records on
                   `_project_regen_units`, not ship.
          None   — not judgeable (project dir missing, non-runnable/asset-only
                   project, or the check itself errored). Caller treats as no-op.
        """
        # The unit(s) to re-arm when this gate returns False. Defaults to the
        # entry-point owner; the wirer/parse gate overwrites it with the exact
        # unit whose authored script fails to compile. The caller re-arms these
        # specific targets instead of unconditionally rebuilding integration_pass
        # (which was fine and masking the real defect).
        self._project_regen_units = ["integration_pass"]
        try:
            from conductor.quality import validate_completeness, format_completeness_report
            from pathlib import Path

            project_dir = Path(self.workspace) / "projects" / plan.spec.id / "units"
            if not project_dir.exists():
                print(f"[conductor] Completeness (project): {project_dir} missing — skipped")
                return None

            platform = "phaser"  # resolved in _decompose; plan units carry it
            if plan.units:
                platform = getattr(plan.units[0], "platform", "phaser") or "phaser"

            _plat_low = (platform or "").lower()
            _is_godot = any(tok in _plat_low for tok in ("godot", "gdscript"))

            # ── three.js IMPORT CONTRACT: every relative import between units must resolve to a
            # real file. The integration unit writes `../enemy_waves/EnemyWaves.js` for modules the
            # sibling never had (T7 dd83ac34, T5 f93d21f6); the merger then finds no real boot, falls
            # back to a lone renderer or the seed, and the LLM units never run. Name each missing
            # import with the sibling's real files and exports, and regenerate the importer.
            if "three" in _plat_low:
                try:
                    from conductor import ts_check as _tsc
                    # Mechanical repairs first (wrong relative paths, folders without an index): they
                    # cost no model round. What remains is a real naming mistake worth a regeneration.
                    for _rl in _tsc.repair_relative_imports(project_dir)[:20]:
                        print(f"[conductor] 🔧 three.js import repair: {_rl}")
                    for _rl in _tsc.repair_named_imports(project_dir)[:20]:
                        print(f"[conductor] 🔧 three.js import name repair: {_rl}")
                    for _rl in _tsc.mark_type_imports(project_dir)[:20]:
                        print(f"[conductor] 🔧 three.js type-only import marked: {_rl}")
                    for _rl in _tsc.strip_void_type_refs(project_dir)[:20]:
                        print(f"[conductor] 🔧 three.js type reference stripped: {_rl}")
                    # A unit that imports a sibling file of its own folder it never wrote: write just that module from what the
                    # importers expect of it, instead of regenerating the whole unit (which moves the hole elsewhere).
                    try:
                        _missing = _tsc.missing_sibling_modules(project_dir)
                        if _missing:
                            from core.llm import llm_call as _llm_call
                            for _mm in _missing:
                                _ctx = []
                                for _imp, _names in list(_mm["importers"].items())[:3]:
                                    try:
                                        _src = (project_dir / _imp).read_text(encoding="utf-8", errors="replace")[:3500]
                                    except Exception:
                                        _src = ""
                                    _ctx.append(f"// {_imp} imports {', '.join(_names) or 'the module as a whole'}:\n{_src}")
                                _prompt = (
                                    f"Write the TypeScript module `{_mm['target']}` for a three.js game. Other files in the same unit import it "
                                    f"but it was never written. It must export every name they import ({'; '.join(sorted({n for v in _mm['importers'].values() for n in v})) or 'see the code'}), "
                                    "with signatures that match how the importing code calls them. Real working code, no placeholders, no TODO. "
                                    "Import three only as `import * as THREE from 'three'`. Output ONLY the file's code in one ```ts block.\n\n"
                                    + "\n\n".join(_ctx))
                                _raw = await _llm_call(_prompt, system="You write one TypeScript module exactly as asked.", mode="code")
                                _m = re.search(r"```(?:ts|typescript)?\s*\n(.*?)```", _raw or "", re.S)
                                _code = (_m.group(1) if _m else (_raw or "")).strip()
                                if _code and "export" in _code:
                                    _dst = project_dir / _mm["target"]
                                    _dst.parent.mkdir(parents=True, exist_ok=True)
                                    _dst.write_text(_code + "\n", encoding="utf-8")
                                    print(f"[conductor] ✍️  wrote missing module {_mm['target']} ({len(_code)} chars) for {_mm['unit']}")
                    except Exception as _mm_e:
                        print(f"[conductor] missing-module completion skipped: {_mm_e}")
                    async def _imp_failures():
                        _imp_fail = _tsc.cross_unit_imports(project_dir)
                        _ids = {u.id for u in plan.units}
                        _imp_fail = {u: m for u, m in _imp_fail.items() if u in _ids}
                        # The integration unit must also IMPORT every gameplay unit: helpers alone leave
                        # nothing to start and the merger boots a silent library (T7 no-boot).
                        if "integration_pass" in _ids and "integration_pass" not in _imp_fail:
                            _unwired = _tsc.unwired_units(project_dir, "integration_pass")
                            _unwired = {u: d for u, d in _unwired.items() if u in _ids}
                            if _unwired:
                                _imp_fail["integration_pass"] = (
                                    ["UNWIRED_INTEGRATION: integration_pass never imports these units, so nothing runs. Ship "
                                     "src/integration/main.ts that imports each one by the exact path and names below, builds "
                                     "the THREE scene/renderer, creates the player, enemies, combat, effects and HUD, and "
                                     "starts the game loop:"]
                                    + [f"{u}: {d}" for u, d in _unwired.items()])
                        # The integration unit must also START the game: a top-level call at load time. Found here, before the merge and
                        # a five-minute browser run, it goes to the patch loop (one short call) instead of a play-gate regen.
                        if "integration_pass" in _ids and "integration_pass" not in _imp_fail:
                            _nb = _tsc.missing_boot(project_dir)
                            if _nb:
                                _imp_fail["integration_pass"] = [_nb]
                        # Compiler errors in the integration unit itself (hud.hide() that does not exist, a call with the
                        # wrong argument count) are knowable before any browser run: regenerate it with the exact lines now
                        # (T7 reached the play gate four times with `hud.showMenu`/`hud.hide` is not a function).
                        if "integration_pass" in _ids and "integration_pass" not in _imp_fail:
                            _tg = getattr(self, "_ts_gate_rounds", {})
                            self._ts_gate_rounds = _tg
                            if _tg.get(plan.spec.id, 0) < 3:
                                _own = [i for i in _tsc.check(project_dir) if i.get("unit") == "integration_pass"]
                                if _own:
                                    _tg[plan.spec.id] = _tg.get(plan.spec.id, 0) + 1
                                    _imp_fail["integration_pass"] = (
                                        ["TYPE_CONTRACT: integration_pass calls members or functions that do not exist or passes the wrong "
                                         "number of arguments. Fix each line below using ONLY the signatures listed in the prompt:"]
                                        + _tsc.summarize(_own, limit=12, per_unit=12).splitlines())
                        return _imp_fail
                    _imp_fail = await _imp_failures()
                    # Patch the blamed files instead of regenerating whole units: a patch is one short call per file, a regeneration
                    # rebuilds every file of the unit and often moves the hole elsewhere. Up to PROSPER_PATCH_ROUNDS (6) patch rounds per project, then regenerate.
                    _pr = getattr(self, "_patch_rounds", {})
                    self._patch_rounds = _pr
                    # Keep patching while each round removes problems (a patch is one short call per file, about a minute; the regeneration
                    # this falls back to takes about five and often brings back what the patches fixed: Harbour Heist h01, 13 -> 8 -> regen).
                    _passes = 0
                    _max_passes = int(os.environ.get("PROSPER_PATCH_PASSES", "4"))
                    while _imp_fail and _passes < _max_passes and _pr.get(plan.spec.id, 0) < int(os.environ.get("PROSPER_PATCH_ROUNDS", "6")):
                        _passes += 1
                        _pr[plan.spec.id] = _pr.get(plan.spec.id, 0) + 1
                        from conductor import patcher as _patcher
                        from core.llm import llm_call as _llm_call2, CURRENT_UNIT as _CUR
                        _any = False
                        for _pu, _pms in list(_imp_fail.items())[:4]:
                            # Nothing runs because the unit never imports the others: that is a missing structure, not a bad line,
                            # and a local patch returned the file unchanged (3eac79a2). Leave it to regeneration.
                            if any(str(x).startswith("UNWIRED_INTEGRATION") for x in _pms):
                                continue
                            _facts = ""
                            _lines = list(_pms)
                            if _pu == "integration_pass":
                                _facts = "Ready-made import lines (exact paths and names):\n" + "\n".join(_tsc.import_lines(project_dir)[:30])
                                _real = _tsc.surface_for_errors(project_dir, _pms)
                                if _real:
                                    _facts += "\n\nREAL members of the types the compiler complained about (use ONLY these, never invent others):\n" + "\n".join(_real)
                                _main = next((f.relative_to(project_dir / _pu).as_posix() for f in sorted((project_dir / _pu).rglob("main.ts"))), None)
                                if _main:
                                    _lines = [x if re.match(r"\s*[\w./@-]+\.(?:ts|js):", x) else f"{_main}: {x}" for x in _lines]
                            _tk = _CUR.set(f"patch:{_pu}")
                            try:
                                _w = await _patcher.patch_files(project_dir, _pu, _lines, _llm_call2, context=_facts)
                            finally:
                                _CUR.reset(_tk)
                            _any = _any or bool(_w)
                        if _any:
                            for _rl in _tsc.repair_relative_imports(project_dir)[:20] + _tsc.repair_named_imports(project_dir)[:20] + _tsc.mark_type_imports(project_dir)[:20]:
                                print(f"[conductor] 🔧 after patch: {_rl}")
                            _before = {u: len(m) for u, m in _imp_fail.items()}
                            _imp_fail = await _imp_failures()
                            _after = {u: len(m) for u, m in _imp_fail.items()}
                            print(f"[conductor] 🩹 patch round {_pr[plan.spec.id]}: problems {_before} → {_after}")
                            if sum(_after.values()) >= sum(_before.values()):
                                break                  # no progress: more rounds of the same patch would not help, regenerate
                        else:
                            break                      # nothing was patchable (e.g. an unwired unit): regenerate
                    if _imp_fail:
                        _idetail = "\n".join(f"[{u}] {x}" for u, ms in _imp_fail.items() for x in ms[:8])[:2400]
                        print(f"[conductor] ❌ three.js import contract: {dict((u, len(m)) for u, m in _imp_fail.items())}")
                        for _u, _ms in _imp_fail.items():
                            for _m in _ms[:8]:
                                print(f"[conductor]    ↳ [{_u}] {_m[:240]}")
                        for _u, _ms in _imp_fail.items():
                            self.store.append_event(BuildEvent(
                                project_id=plan.spec.id, unit_id=_u, kind="unit.wiring",
                                payload={"verdict": "IMPORT_CONTRACT", "files": [m.split(":")[0] for m in _ms[:8]],
                                         "error": ("Imports that resolve to no file. Import only files and names that exist:\n"
                                                   + "\n".join(_ms[:8]))[:1500], "action": "REGEN_WIRING"}))
                        self._project_regen_units = list(_imp_fail)
                        self._persist_regen_evidence(plan.spec.id, {
                            "gate": "threejs-import-contract", "verdict": "IMPORT_CONTRACT",
                            "unit": ", ".join(self._project_regen_units), "detail": _idetail})
                        return False
                except Exception as _ic_e:
                    print(f"[conductor] three.js import check skipped: {_ic_e}")

            # ── Godot assembly (wirer) runs BEFORE the gate so the gate judges
            # the WIRED game, not the bare entry points. Flat-packs scripts to
            # res://scripts/, registers constants as class_names, binds bare
            # class refs via const preload, adds InputMap actions, and renders
            # game_root.gd + Main.tscn that instantiate the discovered gameplay
            # components. Non-blocking: a wirer failure surfaces as NOT_PLAYABLE
            # (recorded) but does not itself throw — the gate decides below.
            assembly_report = None
            if _is_godot and project_dir.is_dir():
                try:
                    from core.godot_wirer import assemble_godot
                    from core import godot_scenes as _gscn
                    _required_scenes = _gscn.manifest(plan.units, getattr(plan, "frontend_plan", None))
                    from conductor.platform_routing import dimension_of as _dim_of
                    _adim = _dim_of(plan.spec.genre, f"{plan.spec.title} {plan.spec.one_liner or ''} "
                                                     f"{plan.spec.description}")
                    assembly_report = assemble_godot(project_dir, platform, required_scenes=_required_scenes,
                                                     dimension=_adim)
                except Exception as _as_e:
                    print(f"[conductor] ⚠️  Godot assembly skipped: {_as_e}")
                    assembly_report = {"status": "ERROR", "reason": str(_as_e)}
                    import traceback; traceback.print_exc()

            # ── Godot SCENE CONTRACT: every required scene has one owning unit. A scene nobody
            # shipped (the assembler wrote a bootable stand-in) or a malformed .tscn is the owner's
            # defect, and naming the exact file beats letting the parse probe report a preload
            # error against whichever script happened to mention it.
            if _is_godot and assembly_report and assembly_report.get("status") == "WIRED":
                _scene_fail: Dict[str, List[str]] = {}
                for _k, _o in (assembly_report.get("scenes_synthesized") or {}).items():
                    _scene_fail.setdefault(_o, []).append(
                        f"res://scenes/{_k}.tscn is missing: you must ship it as scenes/{_k}.tscn in your unit")
                for _sn, _probs in (assembly_report.get("scene_defects") or {}).items():
                    _stem = _sn[:-5]
                    _o = _required_scenes.get(_stem) or self._godot_owner_units(
                        project_dir, plan, f"res://scenes/{_sn}")[0]
                    _scene_fail.setdefault(_o, []).extend(f"{_sn}: {x}" for x in _probs[:6])
                for _sp, _names in (assembly_report.get("autoload_defects") or {}).items():
                    _parts = _sp.split("/")
                    _o = _parts[1] if len(_parts) > 2 and _parts[0] == "scripts" else ""
                    if _o and _o in {u.id for u in plan.units}:
                        _scene_fail.setdefault(_o, []).append(
                            f"{_sp}: uses {', '.join(_names[:4])} as a global but nothing defines it; no autoload or "
                            f"class_name provides it. Declare it in your own project.godot [autoload] (and ship the "
                            f"script) or define a class_name, or stop using it")
                for _sp, _hits in (assembly_report.get("godot3_defects") or {}).items():
                    _parts = _sp.split("/")
                    _o = _parts[1] if len(_parts) > 2 and _parts[0] == "scripts" else ""
                    if _o and _o in {u.id for u in plan.units}:
                        _scene_fail.setdefault(_o, []).append(f"{_sp}: Godot 3 syntax in a Godot 4 project: "
                                                              + "; ".join(_hits[:4]))
                if _scene_fail:
                    _detail = "\n".join(f"[{o}] {m}" for o, ms in _scene_fail.items() for m in ms)[:2000]
                    print(f"[conductor] ❌ Godot scene contract: {dict(list(_scene_fail.items())[:6])}")
                    for _o, _ms in _scene_fail.items():
                        self.store.append_event(BuildEvent(
                            project_id=plan.spec.id, unit_id=_o, kind="unit.wiring",
                            payload={"verdict": "SCENE_CONTRACT", "files": [m.split(" ")[0] for m in _ms],
                                     "error": "\n".join(_ms)[:1500], "action": "REGEN_WIRING"}))
                    self._project_regen_units = list(_scene_fail)
                    self._persist_regen_evidence(plan.spec.id, {
                        "gate": "godot-scene-contract", "verdict": "SCENE_CONTRACT",
                        "unit": ", ".join(self._project_regen_units), "detail": _detail})
                    return False

            # ── Godot HEADLESS PARSE PROBE: boot the wired tree once headless
            # and collect any SCRIPT ERROR on a flat res://scripts/<unit>/...gd
            # file. This catches authored-code parse defects (bad API like
            # Vector2.clamped(), missing const members) that the wirer must not
            # hide by rewriting gameplay. Each failure maps back to its OWNING
            # UNIT so the always-regen loop re-arms that unit with evidence —
            # never approving a script that won't compile.
            godot_parse_failures: Dict[str, List[str]] = {}
            if _is_godot and assembly_report and assembly_report.get("status") == "WIRED":
                try:
                    from core.godot_wirer import GODOT_BIN
                    import subprocess as _sp
                    if not GODOT_BIN:
                        raise RuntimeError("Godot binary not found")
                    # Import first: an un-imported project reports every texture as
                    # "referenced non-existent resource", which read as a wiring failure and
                    # burned repair rounds on units whose assets were fine.
                    try:
                        _sp.run([GODOT_BIN, "--headless", "--path", str(project_dir), "--import"],
                                capture_output=True, text=True, timeout=180)
                    except Exception as _ie:
                        print(f"[conductor] ⚠️  Godot import skipped: {_ie}")
                    _log = _sp.run([GODOT_BIN, "--headless", "--path", str(project_dir),
                                    "--quit-after", "120"],
                                   capture_output=True, text=True, timeout=60)
                    errs = (_log.stdout or "") + "\n" + (_log.stderr or "")
                    # Opening  A SCRIPT ERROR brings a res://scripts/<unit>/<x>.gd
                    # path on the NEXT line. Map each failure to its owning unit.
                    lines = errs.splitlines()
                    for i, ln in enumerate(lines):
                        if "SCRIPT ERROR" not in ln:
                            continue
                        for j in range(i, min(i + 3, len(lines))):
                            # "Preload file res://scripts/<owner>/x.gd does not exist": the file is missing, so the
                            # unit at fault is the one whose script preloads it (the `at:` line), not the named owner.
                            if "Preload file" in lines[j] and "does not exist" in lines[j]:
                                continue
                            pm = re.search(r"res://scripts/([^/\"']+)/([^:\"' ]+\.gd)", lines[j])
                            if pm:
                                godot_parse_failures.setdefault(pm.group(1), []).append(pm.group(2))
                                # "Value of type res://scripts/<a>/x.gd cannot be assigned to a variable of type T": the
                                # script's unit (a) and the unit whose code declares the variable (the `at:` line) both
                                # own the fix: x.gd must extend T, or the variable must take x.gd's real type.
                                if "cannot be assigned" in lines[j]:
                                    for k in range(j + 1, min(j + 3, len(lines))):
                                        pm2 = re.search(r"res://scripts/([^/\"']+)/([^:\"' ]+\.gd)", lines[k])
                                        if pm2:
                                            godot_parse_failures.setdefault(pm2.group(1), []).append(pm2.group(2))
                                            break
                                break
                    # Collect the raw error lines too (SCRIPT ERROR + the Parse
                    # Error detail) so regen evidence embeds the EXACT defect the
                    # regenerated unit must fix, not just the owning filenames.
                    _err_detail = "\n".join(
                        ln.strip() for ln in lines if any(
                            k in ln for k in ("SCRIPT ERROR", "Parse Error", "at: GDScript")
                        )
                    )[:2000]
                    # Show the offending source: a line number alone gives the regenerating unit
                    # nothing to act on (G7 player.gd:245 "Expected : after class declaration").
                    try:
                        _shown = []
                        for _m in re.finditer(r"at: GDScript::reload \(res://(scripts/[^:)]+\.gd):(\d+)\)", _err_detail):
                            _f = project_dir / _m.group(1)
                            if _f.is_file() and _m.group(0) not in _shown:
                                _src = _f.read_text(encoding="utf-8", errors="replace").splitlines()
                                _n = int(_m.group(2))
                                _ctx = "\n".join(f"    {i + 1}: {_src[i]}" for i in range(max(_n - 3, 0), min(_n + 1, len(_src))))
                                _shown.append(_m.group(0))
                                _err_detail += f"\nSOURCE {_m.group(1)}:{_n}\n{_ctx}"
                        # "Invalid access to property or key 'X' on a base object of type 'C (file.gd)'": say who uses X and what
                        # the file really declares, so the owner adds the member (or the user stops using it).
                        # "Nonexistent function 'X' in base 'Node (file.gd)'": same defect, a call instead of a property.
                        # The unit that owns file.gd must provide X; the caller must use what file.gd really offers.
                        for _m in re.finditer(r"Nonexistent function '(\w+)[^']*' in base '[^']*\((\w+\.gd)\)'", _err_detail):
                            _prop, _gdname = _m.group(1), _m.group(2)
                            # scripts live at scripts/<unit>/file.gd (flat) or <unit>/scripts/<unit>/file.gd: the folder is the unit
                            _owner_unit = next((g.parent.name for g in project_dir.rglob(_gdname)
                                                if "_prosper" not in g.parts and ".godot" not in g.parts
                                                and g.parent.name in {u.id for u in plan.units}), None)
                            if _owner_unit:
                                godot_parse_failures.setdefault(_owner_unit, []).append(_gdname)
                            # The name may be a SIGNAL on that script (a signal bus): then the call is wrong, not the
                            # script. Adding `func x` beside `signal x` is a parse error (G7 bus_events.gd set_wave).
                            _is_signal = False
                            for _g in project_dir.rglob(_gdname):
                                if "_prosper" in _g.parts or ".godot" in _g.parts:
                                    continue
                                if re.search(r"^\s*signal\s+" + re.escape(_prop) + r"\b", _g.read_text(encoding="utf-8", errors="replace"), re.M):
                                    _is_signal = True
                                    break
                            if _is_signal:
                                _err_detail += (f"\nWRONG CALL '{_prop}()': {_gdname} declares `signal {_prop}`, not a function. The caller "
                                                f"must write `<bus>.{_prop}.emit(...)` (to fire it) or `<bus>.{_prop}.connect(...)` (to listen). "
                                                f"Do NOT add `func {_prop}` to {_gdname}: a function and a signal cannot share a name.")
                            else:
                                _err_detail += (f"\nMISSING FUNCTION '{_prop}()': {_gdname} has no such function. Its owner "
                                                f"({_owner_unit or 'unknown'}) must add `func {_prop}(...)` to {_gdname}, or the caller must use the "
                                                f"functions {_gdname} really declares.")
                        for _m in re.finditer(r"Invalid access to property or key '(\w+)' on a base object of type '[^']*\((\w+\.gd)\)'", _err_detail):
                            _prop, _gdname = _m.group(1), _m.group(2)
                            _users, _decl = [], []
                            for _g in project_dir.rglob("*.gd"):
                                if "_prosper" in _g.parts or ".godot" in _g.parts:
                                    continue
                                _t = _g.read_text(encoding="utf-8", errors="replace")
                                if _g.name == _gdname:
                                    _decl = re.findall(r"^\s*(?:signal|var|const|func)\s+(\w+)", _t, re.M)[:40]
                                for _i, _l in enumerate(_t.splitlines()):
                                    if re.search(r"\b" + _prop + r"\b", _l) and _g.name != _gdname:
                                        _users.append(f"{_g.relative_to(project_dir).as_posix()}:{_i + 1}: {_l.strip()[:110]}")
                            _err_detail += (f"\nMISSING MEMBER '{_prop}': {_gdname} declares only: {', '.join(_decl) or '(file not found)'}. "
                                            f"Used by: {' | '.join(_users[:4]) or 'unknown'}. Either {_gdname} declares `{_prop}` (add it) "
                                            f"or the caller stops using it.")
                        _err_detail = _err_detail[:3600]
                    except Exception as _se:
                        print(f"[conductor] parse-source excerpt skipped: {_se}")
                except Exception as _pe:
                    print(f"[conductor] ⚠️  Godot parse probe skipped: {_pe}")
                    import traceback; traceback.print_exc()
                if godot_parse_failures:
                    try:
                        from conductor.platform_routing import dimension_of as _dim_j
                        _jm = _dim_j(plan.spec.genre, f"{plan.spec.title} {plan.spec.one_liner or ''} {plan.spec.description}")
                    except Exception:
                        _jm = "2d"
                    if await self._godot_jules(plan, project_dir, _jm, "parse-failed", _err_detail):
                        godot_parse_failures.clear()
                if godot_parse_failures:
                    print(f"[conductor] ❌ Godot parse failures (authored-code): "
                          f"{dict(list(godot_parse_failures.items())[:6])}")
                    for unit, files in godot_parse_failures.items():
                        self.store.append_event(BuildEvent(
                            project_id=plan.spec.id, unit_id=unit,
                            kind="unit.wiring",
                            payload={
                                "verdict": "PARSE_FAIL",
                                "files": list(dict.fromkeys(files)),
                                "error": _err_detail,
                                "action": "REGEN_WIRING",
                            },
                        ))
                    # Record the EXACT owning units so the caller re-arms them,
                    # not the unrelated entry-point owner integration_pass.
                    _units = [u for u in godot_parse_failures.keys()]
                    # Cross-script contract mismatch: a "Cannot find member" error
                    # in a referencing script points at a PRELOADED constants/class
                    # file in ANOTHER unit that lacks the member. Re-arming only
                    # the consumer re-emits the same wrong preload each round and
                    # can't fix it (that file is another unit's). Also re-arm the
                    # owner of the referenced file so the member can actually be
                    # provided. Match `in base "res://scripts/<owner>/<file>.gd"`.
                    _known_units = {u.id for u in plan.units}
                    for _m in re.finditer(r'in base "res://scripts/([^/\"]+)/[^"]+\.gd"', _err_detail):
                        _owner = _m.group(1)
                        if _owner in _known_units and _owner not in _units:
                            _units.append(_owner)
                    self._project_regen_units = _units or ["integration_pass"]
                    # Persist the actual Godot parse error so the regenerated
                    # unit's LLM is told precisely what to fix (bad API, missing
                    # const member) instead of regenerating blind and re-emitting
                    # the same defect each round.
                    self._persist_regen_evidence(plan.spec.id, {
                        "gate": "godot-parse-probe",
                        "verdict": "PARSE_FAIL",
                        "unit": ", ".join(self._project_regen_units),
                        "detail": _err_detail or str(dict(godot_parse_failures)),
                    })
                    return False

            # ── Godot PLAY GATE: the parse probe above only sees `SCRIPT ERROR` lines, so
            # a game that boots into an empty scene passed it (Lantern Hopper: completeness
            # 1.0, verified, one flat colour on screen). Export it to the web and play it
            # in headless Chromium; a blank or erroring game re-arms the owning units with
            # the exact evidence. PROSPER_GODOT_PLAY=0 turns this off.
            if _is_godot and assembly_report and assembly_report.get("status") == "WIRED" \
                    and os.environ.get("PROSPER_GODOT_PLAY", "1") != "0":
                _gp = None
                try:
                    from conductor import godot_play as _godot_play
                    # keep the frames next to the project (not in units/, which regen clears)
                    _shots = project_dir.parent / "godot_play"
                    from conductor.platform_routing import dimension_of as _dim_of
                    _gmode = _dim_of(plan.spec.genre, f"{plan.spec.title} {plan.spec.one_liner or ''} "
                                                      f"{plan.spec.description}")
                    _gp = _godot_play.check(project_dir, keep=_shots, mode=_gmode)
                except Exception as _gpe:
                    print(f"[conductor] ⚠️  Godot play gate skipped: {_gpe}")
                if _gp and _gp.get("verdict") != "not-run":
                    _gv = _gp["verdict"]
                    self.store.append_event(BuildEvent(
                        project_id=plan.spec.id, unit_id=None, kind="browser.play",
                        payload={"project_id": plan.spec.id, "platform": "godot", "verdict": _gv,
                                 "detail": (_gp.get("detail") or "")[:1500],
                                 "frames": _gp.get("frames"), "diffs": _gp.get("diffs"),
                                 "shots": _gp.get("shots")},
                    ))
                    print(f"[conductor] 🎮 Godot play gate: {_gv} — {(_gp.get('detail') or '')[:160]}")
                    if _gv != "playable" and await self._godot_jules(plan, project_dir, _gmode, _gv, str(_gp.get("detail") or "")):
                        _gv = "playable"
                    if _gv == "no-world":
                        try:
                            from core import godot_scenes as _gscn_nw
                            _nb = _gscn_nw.uninstantiated_bodies(project_dir)
                            if _nb:
                                _gp["detail"] = (str(_gp.get("detail") or "") + " Body scripts that nothing creates: "
                                                 + "; ".join(_nb[:4]) + ". The game scene script (game.gd) must instantiate the player.")
                            else:
                                _gp["detail"] = (str(_gp.get("detail") or "") +
                                                 " No script in the project extends a physics body, so nothing can ever be a player. In game.gd `_ready()` "
                                                 "create it in code: `var player := CharacterBody3D.new()`, give it a `CollisionShape3D` (shape = CapsuleShape3D.new()) "
                                                 "and a `MeshInstance3D` (a visible mesh), `add_child(player)`, and add a Camera3D and a light. Move it in "
                                                 "`_physics_process` with `velocity` and `move_and_slide()`. Scripts that extend plain Node (mech.gd) hold logic: "
                                                 "add them as children of the player, do not expect them to be the body.")
                        except Exception as _nb_e:
                            print(f"[conductor] uninstantiated-bodies hint skipped: {_nb_e}")
                    if _gv != "playable":
                        # Keep the assembled tree the gate judged: the next regen round replaces it, and a probe
                        # of the raw units directory skips the wirer and shows a different game.
                        try:
                            import shutil as _sh
                            _snap = Path(project_dir).parent / "debug" / "last_play_tree"
                            _sh.rmtree(_snap, ignore_errors=True)
                            _sh.copytree(project_dir, _snap, ignore=_sh.ignore_patterns(".godot", "_stale*", "node_modules"))
                        except Exception as _snap_e:
                            print(f"[conductor] play-tree snapshot skipped: {_snap_e}")
                    if _gv != "playable":
                        _owners = self._godot_owner_units(project_dir, plan, _gp.get("detail") or "")
                        self._project_regen_units = _owners or ["integration_pass"]
                        self._persist_regen_evidence(plan.spec.id, {
                            "gate": "godot-play", "verdict": _gv,
                            "unit": ", ".join(self._project_regen_units),
                            "detail": f"The game was exported and played in a browser: {_gv}. "
                                      + (_gp.get("detail") or "")[:1800],
                        })
                        return False

            # ── Roblox verification, layers 1-2: merge the units into one Rojo project, type-check it in strict
            # mode against the Roblox API, and run the pure-rule specs in Lune. A pass is logic-verified only:
            # the real engine (layer 3) and multiplayer behaviour (layer 4) are stated as not verified.
            if "roblox" in _plat_low and project_dir.is_dir() and os.environ.get("PROSPER_ROBLOX_VERIFY", "1") != "0":
                try:
                    from core import roblox_assembler as _ra
                    from conductor import roblox_verify as _rv
                    _rb_dir = project_dir.parent / "roblox_build"
                    _asm = _ra.assemble(project_dir, _rb_dir)
                    _rb = _rv.check(_rb_dir)
                except Exception as _rbe:
                    print(f"[conductor] ⚠️  Roblox verification skipped: {_rbe}")
                    _rb, _asm = None, {}
                if _rb and _rb.get("verdict") != "rbx-not-run":
                    _rv_name = _rb["verdict"]
                    self.store.append_event(BuildEvent(
                        project_id=plan.spec.id, unit_id=None, kind="roblox.verify",
                        payload={"project_id": plan.spec.id, "platform": "roblox", "verdict": _rv_name,
                                 "detail": (_rb.get("detail") or "")[:1500], "layers": "static+logic (engine and multiplayer not verified)",
                                 "conflicts": _asm.get("conflicts", []), "tests": _rb.get("tests")}))
                    print(f"[conductor] 🧱 Roblox verification: {_rv_name} — {(_rb.get('detail') or '')[:160]}")
                    if _rv_name != "rbx-logic-ok" or _asm.get("conflicts"):
                        _known = {u.id for u in plan.units}
                        _owners = [o for o in _ra.owners_of_failures(_rb, _asm.get("provenance", {})) if o in _known]
                        if _asm.get("conflicts") and "integration_pass" in _known and "integration_pass" not in _owners:
                            _owners.append("integration_pass")
                        self._project_regen_units = _owners or (["integration_pass"] if "integration_pass" in _known else [])
                        self._persist_regen_evidence(plan.spec.id, {
                            "gate": "roblox-verify", "verdict": _rv_name,
                            "unit": ", ".join(self._project_regen_units),
                            "detail": (_rb.get("detail") or "")[:1800]
                                      + ("\n" + "\n".join(_asm.get("conflicts", [])) if _asm.get("conflicts") else "")})
                        return False

            # ── License audit: every asset the build ships needs a license record, attribution licenses need
            # a named author, and the credits file the game must carry is written next to the build. Advisory by
            # in a developer build (a gap is logged as an event); a blocked audit fails the build when PROSPER_LICENSE_BLOCK=1 or in a release build (core.release).
            try:
                from conductor.packs import licenses as _lic
                _la = _lic.audit(project_dir, os.environ.get("PROSPER_LICENSE_POLICY", "commercial"))
                if _la["records"]:
                    (Path(project_dir) / "ATTRIBUTIONS.md").write_text(
                        _lic.attribution_markdown(_la["records"], f"{plan.spec.title} - asset credits"), encoding="utf-8")
                self.store.append_event(BuildEvent(
                    project_id=plan.spec.id, unit_id=None, kind="license.audit",
                    payload={"ok": _la["ok"], "licenses": _la["licenses"], "blocked": _la["blocked"][:6],
                             "warnings": _la["warnings"][:6], "uncovered": len(_la["uncovered"]), "files": _la["files"]}))
                if not _la["ok"]:
                    print(f"[conductor] license audit: {len(_la['blocked'])} blocked ({_la['blocked'][0]['reason'][:120]})")
                    from core.release import license_block_enabled as _lbe
                    if _lbe():
                        self._persist_regen_evidence(plan.spec.id, {
                            "gate": "license-audit", "verdict": "LICENSE_BLOCKED", "unit": "asset_manifest",
                            "detail": "; ".join(b["reason"] for b in _la["blocked"][:4])})
                        self._project_regen_units = ["asset_manifest"] if "asset_manifest" in {u.id for u in plan.units} else []
                        return False
            except Exception as _le:
                print(f"[conductor] license audit skipped: {_le}")

            result = validate_completeness(project_dir, platform, scope="project")
            print(f"[conductor] 🎮 Project completeness check ({platform}): "
                  f"score {result.completeness_score:.0%}, "
                  f"{'PASS' if result.valid else '⚠️  ISSUES'}")

            # Only engine/runnable platforms can be gated on missing entry
            # points. Asset/contract projects have no boot entry point to find.
            _plat_low = (platform or "").lower()
            _runnable_platform = any(tok in _plat_low for tok in (
                "godot", "gdscript", "phaser", "javascript", "js", "roblox",
                "pygame", "unity", "web", "html",
            ))
            if not result.valid and result.missing_entry_points and _runnable_platform:
                print(format_completeness_report(result))
                print(f"[conductor] ❌ Project {plan.spec.id} is NOT runnable: "
                      f"missing {', '.join(result.missing_entry_points)}.")
                # Persist a distinct regen evidence so the always-regen loop and
                # the UI see a real defect, not a silent PASS.
                self.store.append_event(BuildEvent(
                    project_id=plan.spec.id,
                    unit_id="integration_pass",
                    kind="unit.completeness",
                    payload={
                        "score": result.completeness_score,
                        "valid": False,
                        "errors": result.errors,
                        "missing_entry_points": result.missing_entry_points,
                        "action": "REGEN_ENTRY_POINT",
                    },
                ))
                return False

            # ── Godot WIRING gate: if the assembler could not wire a playable
            # scene graph (no gameplay driver among the emitted scripts), the
            # archive is NOT playable regardless of entry points. This is the
            # "runnable != playable" guard. Regen the offending unit(s) with
            # evidence instead of shipping a boot-only game.
            if _is_godot and assembly_report:
                if assembly_report.get("status") != "WIRED":
                    _why = assembly_report.get("reason", "unknown assembly failure")
                    print(f"[conductor] ❌ Godot {plan.spec.id} NOT_PLAYABLE: {_why}")
                    self.store.append_event(BuildEvent(
                        project_id=plan.spec.id, unit_id=None,
                        kind="unit.wiring",
                        payload={
                            "verdict": "NOT_PLAYABLE",
                            "reason": _why,
                            "action": "REGEN_WIRING",
                        },
                    ))
                    print(f"[conductor] 🔄 Godot {plan.spec.id}: gaming-not-player, "
                          f"regenning under wiring gate.")
                    return False

            if not result.valid:
                print(format_completeness_report(result))
                # ── Placeholder/completeness gate → always-regen (no dead stubs) ──
                # A project whose placeholder scan is invalid (too many `pass`/
                # TODO/stub files) is NOT a deliverable game. Map each flagged
                # file back to its OWNING UNIT and return False so the always-regen
                # loop re-arms those units (cache-cleared, evidence-fed) — the same
                # convergence mechanism as the parse gate — instead of printing
                # the report and shipping a stub-filled archive.
                if result.placeholder_files:
                    # Allowed owners = the actual unit ids in this plan, so a
                    # bare subfolder segment (`scripts/player/movement.gd` →
                    # `player`) is never mistaken for a unit.
                    _known = {u.id for u in plan.units}
                    _stub_units = []
                    for _pf in result.placeholder_files:
                        _segs = _pf.replace("\\", "/").split("/")
                        _cand = None
                        # Prefer `units/<unit>/...` shape: unit = seg right after "units".
                        if "units" in _segs:
                            _u = _segs[_segs.index("units") + 1]
                            if _u in _known:
                                _cand = _u
                        # Else `scripts/<unit>/...` shape: unit = seg after "scripts",
                        # but only if it's a real unit id.
                        if _cand is None and "scripts" in _segs:
                            _s = _segs[_segs.index("scripts") + 1]
                            if _s in _known:
                                _cand = _s
                        if _cand and _cand not in _stub_units:
                            _stub_units.append(_cand)
                    if _stub_units:
                        self._project_regen_units = _stub_units
                        print(f"[conductor] ❌ Project {plan.spec.id} PLACEHOLDER_STUB: "
                              f"re-arming {', '.join(_stub_units)} (from "
                              f"{len(result.placeholder_files)} stub files).")
                        # Embed the exact stub files as evidence so regenerated
                        # units know what to fill in, not regenerate blind.
                        self._persist_regen_evidence(plan.spec.id, {
                            "gate": "completeness-placeholder",
                            "verdict": "PLACEHOLDER_STUB",
                            "unit": ", ".join(_stub_units),
                            "detail": "; ".join(str(f) for f in result.placeholder_files[:20]),
                        })
                        return False

            # Persist as an event for the build record + UI.
            self.store.append_event(BuildEvent(
                project_id=plan.spec.id,
                unit_id=None,
                kind="quality.completeness",
                payload={
                    "score": result.completeness_score,
                    "valid": result.valid,
                    "errors": result.errors,
                    "placeholder_files": result.placeholder_files,
                    "missing_entry_points": result.missing_entry_points,
                },
            ))
            return True
        except Exception as e:
            print(f"[conductor] Completeness (project) check error: {e}")
            import traceback; traceback.print_exc()
            return None

    async def _run_post_merge_verification(self, plan: ProjectPlan) -> bool:
        """Run L3/L4 verification on the integrated output after all units build.

        Returns a verdict that actually GATES the build:
          True   — post-merge checks passed (or were advisories at low tier).
          False  — a blocking gate failed (L3/L4 hard fail, or a browser-native
                   build that is not playable / crashed the harness).
          None   — not judged at all (half-built tree; caller treats as not-blocking).
        Previously this returned nothing: `ok = False` was set then discarded, and
        every caller ignored the result and returned True — so no post-merge gate
        ever failed a build. (playability-gate §1.1)
        """
        # BUG-013: never run the post-merge / browser gate over a NOT-yet-fully-
        # approved tree (a mid-build re-fire can return drive() while another
        # loop is still patching a unit). Require every unit to be APPROVED
        # before we merge + judge playability; otherwise skip with an honest log.
        if not getattr(plan, "units", None):
            print("[conductor] post-merge skipped: plan has no units")
            return None
        units_state = {}
        try:
            for u in plan.units:
                units_state[u.id] = self.store.get_unit_state(plan.spec.id, u.id)
        except Exception:
            pass
        if units_state:
            pending = [uid for uid, st in units_state.items()
                       if st is None or getattr(st, "value", st) != "approved"]
            if pending:
                # BUG-018: a hard-parked FRONTEND/UI unit must NOT sink an
                # otherwise-complete build. The merger's fallback-boot guard
                # produces a guaranteed-playable boot from the approved
                # core_gameplay regardless of the UI unit's state, so a parked
                # polish unit is covered. Only block the merge when a real
                # backend/service/integration unit is unfinished — a missing
                # backend is the only thing that leaves nothing runnable.
                frontend_ids = {
                    u.id for u in plan.units
                    if getattr(u, "kind", None) == UnitKind.FRONTEND
                }
                critical_pending = [uid for uid in pending if uid not in frontend_ids]
                # Once integration_pass is approved, a sibling parked in
                # AWAITING_REVIEW is not part of the game: the generated
                # wiring leaves parked units out (b94f98b3: balance_validator,
                # a sim/test tool, held the post-merge gate back forever).
                if getattr(units_state.get("integration_pass"), "value", None) == "approved":
                    critical_pending = [uid for uid in critical_pending
                                        if getattr(units_state.get(uid), "value", None) != "awaiting_review"]
                if critical_pending:
                    print(f"[conductor] post-merge SKIPPED: {len(critical_pending)} "
                          f"critical unit(s) not approved yet "
                          f"({','.join(sorted(critical_pending)[:6])}) — not judging a half-built tree")
                    return None
                # Only frontend/UI units remain unfinished → fall through to merge;
                # the merger's fallback-boot guard will produce a runnable boot.
                print(f"[conductor] post-merge CONTINUES: {len(pending)} frontend unit(s) "
                      f"unapproved ({','.join(sorted(pending))}) — covered by the "
                      f"fallback-boot guard; judging playability of the approved core game.")
        try:
            from conductor.verification_wiring import get_wiring
            from conductor.required_levels import tier_for_unit
            from conductor.verify_l3 import verify_l3
            from conductor.verification_wiring import verify_l4_adapter

            # Determine plan-level tier as the max over all units.
            tier = max((tier_for_unit(u) for u in plan.units), default=1)

            # Build a lightweight merged_service manifest for L3/L4 closures.
            pid = plan.spec.id
            root = self.workspace / "projects" / pid
            units_dir = root / "units"
            # ── PHASE 1: a merger that failed must FAIL the build, not be judged. ──
            # If _ensure_browser_entrypoint recorded .merge_failed, the merged tree
            # is a diagnostic stub (unresolved imports / dead stubs), NOT a game.
            # The user's build did not materialize; report MERGE_FAILED and stop
            # rather than running L3/L4 against a fabricated non-game.
            # Merge THIS round's tree before judging it. The check used to read
            # whatever marker sat on disk, and the merge only ran further down:
            # a80199bd's integration_pass passed every gate and was blocked by
            # a .merge_failed left by a failed merge hours earlier, then its
            # fresh output was deleted for regen without ever being merged.
            for _stale in (".merge_failed", "__MERGE_MANIFEST__.json"):
                (units_dir / _stale).unlink(missing_ok=True)
            _entry_done = False
            try:
                self._ensure_browser_entrypoint(
                    pid, units_dir, (plan.spec.platform or "phaser+js").lower())
                _entry_done = True
            except Exception as _early_e:
                print(f"[conductor] early entrypoint merge failed: {_early_e}")
            mf = units_dir / ".merge_failed" if units_dir else None
            if mf and mf.is_file():
                try:
                    mf_data = json.loads(mf.read_text(encoding="utf-8"))
                except Exception:
                    mf_data = {"outcome": "MERGE_FAILED", "reason": "unknown"}
                print(f"[conductor] ⛔ Blocking: {pid} MERGED to a non-game "
                      f"({mf_data.get('reason')}) — refusing to run post-merge "
                      f"verification on a fabricated deliverable.")
                self._persist_regen_evidence(pid, {
                    "gate": "merge",
                    "verdict": "merge-failed",
                    "detail": f"{mf_data.get('reason')}",
                })
                # This used to dead-end here (`return False` with no regen
                # unit ever set), which the caller's regen loop can't act on
                # — the exact gap already closed for the browser play-gate's
                # own HARD FAIL branch, just missed here because this is a
                # separate, earlier check (static dead-stub detection on the
                # merged tree, before a browser is ever booted). A DEAD STUB
                # scene (no input, no moving emitters, empty update) is
                # integration_pass's cross-unit wiring failing to produce a
                # real game, same as an unattributed play-gate failure, so
                # give it the same fallback instead of shipping a permanent
                # failure on the first bad merge.
                if "integration_pass" in {u.id for u in plan.units}:
                    self._project_regen_units = ["integration_pass"]
                    self._play_gate_regen_requested = True
                if await self._rescue(plan, f"the merged units produced no game: {mf_data.get('reason')}"):
                    return True
                # Durable record: a merge that produced no game is a build
                # failure the API/DB must surface (build.completed above only
                # counts per-unit results, all of which individually passed).
                self.store.append_event(BuildEvent(
                    project_id=pid,
                    unit_id=None,
                    kind="build.failed",
                    payload={
                        "stage": "post_merge_merge_gate",
                        "verdict": "merge-failed",
                        "detail": f"{mf_data.get('reason')}",
                        "error": "merged to a non-game (dead stub / unresolved imports)",
                    },
                ))
                return False
            service_trees = {}
            if units_dir.exists():
                for unit_dir in units_dir.iterdir():
                    if unit_dir.is_dir():
                        files = {
                            str(p.relative_to(unit_dir)): p.read_text(encoding="utf-8", errors="replace")
                            for p in unit_dir.rglob("*") if p.is_file() and not "__pycache__" in str(p)
                        }
                        service_trees[unit_dir.name] = files

            merged = {
                "project_id": pid,
                "tier": tier,
                # verify_l3 treats each service as a dict (`.get("id")`, `.get("external_dependencies")`),
                # so emit `[{"id": name}, ...]` — not bare unit-name strings.
                "services": [{"id": name} for name in service_trees.keys()],
                "service_trees": service_trees,
                "platform": plan.spec.platform or "generic",
                "genre": plan.spec.genre or "",
                "compose_path": str(root / "docker-compose.yml"),
            }

            wiring = get_wiring()
            # If the build never merged (no integrate step), synthesize a compose
            # # path hint; L3 may skip gracefully if no compose exists.
            compose_exists = (root / "docker-compose.yml").exists()
            base_compose = str(root / "docker-compose.yml") if compose_exists else None

            def l3_closure(svc):
                platform = svc.get("platform") or plan.spec.platform or "generic"
                ir = {
                    "services": svc.get("services", []),
                    "tier": svc.get("tier", 1),
                    # Forward the real platform/genre so L3 routes to the correct
                    # boot check (godot/phaser/roblox) instead of falling back to
                    # the generic docker-compose boot.
                    "platform": platform,
                    "genre": svc.get("genre") or plan.spec.genre or "",
                    "project_root": root,
                }
                # Backend python services present in the tree? Then the *real*
                # L3 backend boot must run even when the top-level spec platform
                # is a client engine (godot/phaser/roblox). verify_l3's
                # boot_backend_python() is selected directly so the federated
                # services actually boot and serve — not skipped because there
                # is no docker-compose file.
                try:
                    from conductor.verify_l3 import L3Verifier
                    backend_service = self._find_backend_service(service_trees, units_dir)
                    if backend_service:
                        backend_verifier = L3Verifier(ir, base_compose or "", {})
                        backend_ir = dict(ir)
                        backend_ir["merged_root"] = root / "units" / backend_service
                        backend_level = backend_verifier.boot_backend_python()
                        l3res = verify_l3(backend_ir, base_compose or "", {})
                        # Boot adds its own CheckResult ONLY if boot actually ran
                        # (a backend service file existed). Otherwise keep the
                        # regular L3 result so client-forward builds don't fail.
                        if backend_level.tool and backend_level.tool.startswith("backend"):
                            for c in l3res.checks:
                                if c.name == backend_level.name:
                                    break
                            else:
                                l3res.checks.append(backend_level)
                                l3res.verdict = ("FAIL" if backend_level.exit_code != 0
                                                 else l3res.verdict or "PASS")
                        return l3res
                except ImportError:
                    pass
                return verify_l3(ir, base_compose or "", {})

            # §6.4: L4 judges REAL play evidence. `_play_transcript` is written by
            # the browser-play gate (which now runs BEFORE L3/L4) and resolved here
            # at call-time so L4 gets the actual headless-browser transcript.
            _play_transcript = None
            # Also kept for the build-success crystallizer (SPECIAL SECTION 1
            # fix A) which reads the verdict at this function's tail.
            play_v = None

            def l4_closure(svc):
                # L4 operates on the first built unit's directory via the adapter.
                from conductor.models import Unit
                approved_u = next((u for u in plan.units if u.id in svc.get("services", [])), plan.units[0] if plan.units else None)
                if approved_u is None:
                    from conductor.verification_record import CheckResult, LevelResult
                    return LevelResult(level=4, verdict="FAIL", checks=[CheckResult("no_units", "l4", 1, "", "no units to verify", 0)])
                return verify_l4_adapter(approved_u, transcript=_play_transcript)

            # ── CCX runtime-reliability: guarantee a browser-bootable frontend ──
            # §6.4: this runs BEFORE L3/L4 so the browser-play transcript can be
            # fed to L4 (which judges real play evidence, not just source text).
            # A Phaser/JS game that only boots (stuck on the placeholder BootScene)
            # passes boot checks yet cannot be played -> HARD post-merge failure.
            try:
                platform = (plan.spec.platform or "phaser+js").lower()
            except Exception:
                platform = "phaser+js"
            # §6.3: the NEXT two steps are OPTIONAL (entrypoint synthesis + scene
            # contract emission). A failure here must NOT fail the build — these
            # only gate whether the browser gate can run. Wrap them separately.
            scenes_path = None
            try:
                if not _entry_done:
                    self._ensure_browser_entrypoint(plan.spec.id, units_dir, platform)
                self._promote_godot_root(plan.spec.id, units_dir, platform)
                scenes_path = self._emit_scenes_contract(plan, units_dir)
            except Exception as _synth_e:
                print(f"[conductor] Browser entrypoint/scene synthesis skipped (non-blocking): {_synth_e}")
                # §6.2/6.3: if the entrypoint could NOT be synthesized, we cannot
                # judge playability → that is INCONCLUSIVE, a hard gate failure for
                # browser-native builds. Do not proceed to a fake play check.
                if platform and any(tok in platform for tok in ("phaser", "javascript", "js")):
                    print(f"[conductor] HARD FAIL: cannot synthesize browser entrypoint for {plan.spec.id} — cannot judge playability.")
                    self._persist_regen_evidence(plan.spec.id, {
                        "gate": "entrypoint",
                        "verdict": "no-entrypoint",
                        "detail": f"{_synth_e}",
                        "platform": platform,
                    })
                    return False

            # CCX: "does it actually play" — boot the merged tree headless and
            # require a gameplay scene, not just a loading-screen boot. Records
            # a browser.play event with the verdict for evidence. (§6.3) This play
            # gate is NOT optional — its own exception must fail the build, so it
            # gets its own try distinct from the optional-entrypoint try above.
            try:
                play_v = self._verify_browser_playable(plan.spec.id, units_dir, platform, scenes_path,
                                                        family=self._family(plan))
                if play_v:
                    self.store.append_event(BuildEvent(
                        project_id=plan.spec.id,
                        unit_id=None,
                        kind="browser.play",
                        payload=play_v,
                    ))
                    # §6.4: surface the play transcript to L4 (resolved at L4
                    # call-time via the closure cell below).
                    _play_transcript = play_v.get("transcript") or play_v.get("detail") or ""
                    verdict = play_v.get("verdict", "not-run")
                    play_v, verdict = await self._brief_gates(plan, units_dir, play_v, verdict)
                    print(f"[conductor] Browser playability for {plan.spec.id}: {verdict} ({play_v.get('detail','')[:80]})")
                    browser_native = any(tok in platform for tok in ("phaser", "javascript", "js"))
                    # Jules, the repair agent (conductor/repair_agent.py): before failing a
                    # merged browser game, an agent with the full spec and the
                    # gate evidence repairs a working copy until the real gate
                    # passes. Only a gated pass is copied back; every round is
                    # logged to repairs.jsonl so repeat fixes become pipeline fixes.
                    if browser_native and verdict != "playable" and verdict not in ("not-run", "no-run"):   # a gate that could not run is a host problem: no repair agent either
                        play_v, verdict = await self._try_repair(plan, units_dir, platform, play_v, verdict)
                        # the repair agent's own gate is the play gate only: check the repaired build against the brief too
                        play_v, verdict = await self._brief_gates(plan, units_dir, play_v, verdict)
                        if verdict not in ("playable", "not-run", "no-run") and play_v.get("attributed_unit") == "integration_pass" \
                                and str(play_v.get("detail", "")).startswith("BRIEF MISMATCH"):
                            play_v, verdict = await self._try_repair(plan, units_dir, platform, play_v, verdict)
                            play_v, verdict = await self._brief_gates(plan, units_dir, play_v, verdict)
                        _play_transcript = play_v.get("transcript") or play_v.get("detail") or ""
                    if verdict == "playable" and play_v.get("look_fix"):
                        play_v = await self._look_pass(plan, units_dir, platform, play_v)
                    # missing-assets (rc 7) was produced but never gated.
                    # c3b4723c: a gate that timed out ("error") skipped this
                    # block and the build went on to pass post-merge.
                    if verdict in ("not-playable", "frozen", "no-boot", "scene-mismatch", "blank-render",
                                   "missing-assets", "game-error",
                                   "error", "harness-error", "not-run", "no-run") and browser_native:
                        # §1.1: the gate MUST gate. Inconclusive verdicts (harness
                        # error/timeout/not-run) also block for browser-native builds —
                        # a check that could not run has not passed (§6.2). This is
                        # what actually fails a broken build.
                        detail = play_v.get("detail", "")
                        if verdict in ("no-boot", "frozen", "not-playable", "scene-mismatch", "blank-render",
                                       "missing-assets", "game-error") \
                           or verdict in ("error", "harness-error", "not-run", "no-run"):
                            print(f"[conductor] HARD FAIL: {plan.spec.id} is not playable ({verdict}). Marking post-merge verification FAILED. {detail[:160]}")
                            # Close the loop: a playability failure used to
                            # just fail the whole build even when the crash
                            # is squarely one unit's fault (the manual
                            # tracing this session did over and over — read
                            # the stack trace, find the esbuild source-
                            # boundary comment above the crashing line,
                            # identify the unit). Do that automatically here
                            # so the SAME re-arm-and-retry loop that already
                            # exists for missing-entry-point failures also
                            # covers "the merged game boots but throws."
                            if verdict in ("not-run", "no-run"):
                                # The gate could not run (no browser, no GPU path...). That says nothing about any unit, so do NOT hunt for a
                                # culprit and regenerate code: that burned three rounds of LLM calls on a host problem (227fdaa9).
                                print(f"[conductor] ❌ {plan.spec.id}: the play gate could not run ({detail[:160]}). This is a host problem, not the build: "
                                      "fix the browser (PLAYWRIGHT_CHROMIUM_PATH) and rebuild or re-run the gate. Not regenerating any unit.")
                                self.store.append_event(BuildEvent(project_id=plan.spec.id, unit_id=None, kind="build.failed",
                                    payload={"stage": "post_merge_play_gate", "verdict": verdict, "detail": detail, "error": "play gate could not run (host problem)"}))
                                return False
                            _errs = play_v.get("console_errors_detail") or play_v.get("console_errors")
                            _known = {u.id for u in plan.units}
                            _attributed = play_v.get("attributed_unit") if play_v.get("attributed_unit") in _known else None
                            _attributed = _attributed or self._attribute_play_failure_to_unit(units_dir, _errs, _known)
                            if play_v.get("boot_missing"):
                                _attributed = None      # no unit threw: nothing started. Falls through to the integration_pass regen below
                            else:
                                _attributed = _attributed or (play_v.get("ts_owner") if play_v.get("ts_owner") in _known else None)
                            if _attributed:
                                # A regenerated gameplay unit may change its
                                # API; the glue written against the old one
                                # must be rewritten with it (90db5834: the new
                                # CombatSystem took firePlayer(source) while the
                                # kept glue still called firePlayer(x, y, t)).
                                self._project_regen_units = [_attributed] + (
                                    ["integration_pass"] if _attributed != "integration_pass"
                                    and "integration_pass" in _known else [])
                                self._play_gate_regen_requested = True
                                print(f"[conductor] 🎯 attributed play-gate crash to unit "
                                      f"'{_attributed}' from the bundle's source-boundary "
                                      f"comments — re-arming it for targeted regen.")
                            elif "integration_pass" in _known:
                                # No JS exception (or one that didn't map to a
                                # known unit) means no stack trace to walk
                                # back — this covers blank-render (nothing
                                # drawn), frozen (boot stalls with no
                                # exception, e.g. integration_pass's own
                                # bundle failed to compile and the merger
                                # fell back to a stale per-unit demo boot),
                                # no-boot, and scene-mismatch alike. All of
                                # these are silent wiring failures rather
                                # than a crash in one unit's own logic, and
                                # integration_pass owns exactly that
                                # cross-unit wiring — regenerating it with
                                # the failure evidence gives the loop a real
                                # shot instead of hard-failing on something
                                # no unit was ever told to fix.
                                self._project_regen_units = ["integration_pass"]
                                self._play_gate_regen_requested = True
                                print(f"[conductor] 🎯 {verdict} has no crash to attribute — "
                                      "falling back to integration_pass (owns cross-unit "
                                      "wiring) for targeted regen.")
                            # #7: persist exact failure evidence so a targeted re-queue
                            # of the offending unit regenerates WITH the fix context.
                            self._persist_regen_evidence(plan.spec.id, {
                                "gate": "play",
                                "verdict": verdict,
                                "detail": play_v.get("detail", ""),
                                "transcript": play_v.get("transcript", ""),
                                "console_errors": _errs,
                                "exit": play_v.get("exit"),
                                "attributed_unit": _attributed,
                            })
                            # Durable record: the failed play gate must be
                            # queryable (API/DB) even though build.completed has
                            # already been emitted above the per-unit stage.
                            self.store.append_event(BuildEvent(
                                project_id=plan.spec.id,
                                unit_id=None,
                                kind="build.failed",
                                payload={
                                    "stage": "post_merge_play_gate",
                                    "verdict": verdict,
                                    "detail": play_v.get("detail", ""),
                                    "error": f"not playable ({verdict})",
                                },
                            ))
                            return False
                        # non-blocking advisory verdicts fall through
            except Exception as _play_e:
                print(f"[conductor] Browser play gate failed unexpectedly -> post-merge FAILED: {_play_e}")
                return False

            ok = await wiring.run_post_merge_verification(
                merged_service=merged,
                tier=tier,
                verify_l3=l3_closure,
                verify_l4=l4_closure,
            )

            self.store.append_event(BuildEvent(
                project_id=pid,
                unit_id=None,
                kind="post_merge_verification",
                payload={
                    "tier": tier,
                    "l3_l4_passed": bool(ok),
                    "services": list(service_trees.keys()),
                },
            ))
            print(f"[conductor] Post-merge L3/L4 verification (tier {tier}): {'PASS' if ok else 'FAIL/ADVISORY'} for {len(service_trees)} services")
            # #7: persist L3/L4 failure evidence so a targeted re-queue of the
            # offending unit regenerates WITH the exact check failures + play
            # transcript embedded (quality repair loop).
            if not ok:
                self._persist_regen_evidence(pid, {
                    "gate": "post-merge",
                    "verdict": "l3l4-fail",
                    "detail": f"post-merge L3/L4 returned not-pass for tier {tier}",
                    "transcript": _play_transcript or "",
                })

        except Exception as _l3l4_e:
            print(f"[conductor] Post-merge verification error -> FAILED: {_l3l4_e}")
            return False

        # bugs.txt SPECIAL SECTION 1 fix A: the build passed every gate that
        # ran — capture the skill so future builds can reuse it (flywheel).
        # Only fires when the browser-play gate actually judged the build
        # PLAYABLE; never blocks on failure.
        _play_verdict = (play_v or {}).get("verdict", "not-run") if isinstance(play_v, dict) else "not-run"
        # The climb needs a game that plays, not a clean L3/L4: client-side games routinely fail the advisory server
        # checks (auth_on_all_endpoints, rate_limiting_applied), and gating on `ok` meant it never ran in baseline B.
        if _play_verdict == "playable":
            _ud, _pl = locals().get("units_dir"), locals().get("platform")
            if _ud is not None and _pl:
                await self._climb_milestones(plan, _ud, str(_pl), play_v)
        if ok and _play_verdict == "playable":
            await self._crystallize_build_success(plan, play_v, ok)

        return bool(ok)

    async def _godot_jules(self, plan, project_dir, mode: str, verdict: str, detail: str) -> bool:
        """Jules on a Godot game that keeps failing its gates (parse probe or browser play). The unit regen
        loop runs first (PROSPER_GODOT_REPAIR_AFTER failing rounds, default 3); then the repair agent works
        on a copy of the assembled project against the same gates. True when the repair held and its files
        were copied back into the build. At most two repair runs per project per server lifetime."""
        pid = plan.spec.id
        fails = getattr(self, "_godot_fail_rounds", {})
        self._godot_fail_rounds = fails
        fails[pid] = fails.get(pid, 0) + 1
        tries = getattr(self, "_repair_tries", {})
        self._repair_tries = tries
        if fails[pid] < int(os.environ.get("PROSPER_GODOT_REPAIR_AFTER", "3")):
            return False
        try:
            import importlib
            from conductor import repair_agent as _ra
            _ra = importlib.reload(_ra)
            if not _ra.enabled() or tries.get(pid, 0) >= 2:
                return False
            tries[pid] = tries.get(pid, 0) + 1
            self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="repair.start",
                                               payload={"verdict": verdict, "attempt": tries[pid], "platform": "godot"}))
            play_v = {"verdict": verdict, "platform": "godot", "detail": detail,
                      "console_errors_detail": [l for l in detail.splitlines() if l.strip()][:30]}
            print(f"[conductor] 🛠 Jules (godot): {pid} failed {fails[pid]} gate round(s) ({verdict}); starting repair")
            fixed = await asyncio.to_thread(_ra.run_repair, self, plan, Path(project_dir), "godot",
                                            self._family(plan), play_v, mode=mode)
            self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="repair.done", payload={
                "repaired": bool(fixed), "verdict": verdict, "platform": "godot",
                "rounds": (fixed or {}).get("repair_rounds"), "files": (fixed or {}).get("repair_files")}))
            if fixed:
                print(f"[conductor] 🛠 Jules (godot): {pid} repaired in {fixed.get('repair_rounds')} round(s)")
                fails[pid] = 0
                return True
        except Exception as e:
            print(f"[conductor] Jules (godot) skipped for {pid}: {e}")
        return False

    async def _climb_milestones(self, plan, units_dir, platform: str, play_v) -> None:
        """Milestone ladder (conductor/milestones.py): a build that already plays climbs a rung or two that make it more of a
        game; a rung that breaks the gate or games it is put back. PROSPER_MILESTONES=0 turns it off; PROSPER_MILESTONE_RUNGS sets how many."""
        if os.environ.get("PROSPER_MILESTONES", "1") == "0" or not any(t in platform for t in ("phaser", "javascript", "js")):
            return
        pid = plan.spec.id
        try:
            from conductor import milestones as _ms, patcher as _patcher
            from core.llm import llm_call as _llm
            title = getattr(plan.spec, "title", "") or ""
            desc = getattr(plan.spec, "description", "") or ""
            try:
                reply = await _llm(_ms.PROMPT.format(title=title, desc=desc[:900], n=_ms.MAX_RUNGS), system=_ms.SYSTEM, mode="default")
            except Exception:
                reply = None
            rungs = _ms.ladder(title, desc, self._family(plan), lambda _s, _p: reply)[:int(os.environ.get("PROSPER_MILESTONE_RUNGS", _ms.MAX_RUNGS))]

            def _regate():
                for _stale in (".merge_failed", "__MERGE_MANIFEST__.json"):
                    (units_dir / _stale).unlink(missing_ok=True)
                self._ensure_browser_entrypoint(pid, units_dir, platform)
                _scn = units_dir / "scenes.json"
                return self._verify_browser_playable(pid, units_dir, platform, str(_scn) if _scn.is_file() else None,
                                                     family=self._family(plan)) or {}
            out = await _ms.climb(units_dir, rungs, _regate, _llm, _patcher.patch_files, log=lambda m: print(f"[conductor] {pid} {m}"))
            self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="milestones", payload=out))
            if out["climbed"]:
                _regate()   # leave the merged bundle matching the kept source
        except Exception as e:
            print(f"[conductor] milestone ladder skipped for {pid}: {e}")

    async def _brief_gates(self, plan, units_dir, play_v: Dict[str, Any], verdict: str) -> tuple:
        """The brief-fidelity checks (PROSPER_BRIEF_GUARD, PROSPER_BRIEF_VISION) on a build the play gate passed. Returns (play_v, verdict):
        unchanged when everything passes or the checks are off, else a not-playable verdict naming the mismatch."""
        from conductor import brief_lint as _bl_mod
        if verdict == "playable" and _bl_mod.guard_enabled():
            # a build that boots can still show another project's title or broken text: fix a copied title, else fail it into the repair loop with the evidence
            try:
                from conductor import brief_lint
                _bl = brief_lint.lint(units_dir, plan.spec.title)
                if not _bl["ok"]:
                    _edits = brief_lint.fix_titles(units_dir, plan.spec.title)
                    if _edits:
                        self.store.append_event(BuildEvent(project_id=plan.spec.id, unit_id=None, kind="brief.titlefix",
                                                           payload={"edits": _edits[:10]}))
                        _bl = brief_lint.lint(units_dir, plan.spec.title)
                self.store.append_event(BuildEvent(project_id=plan.spec.id, unit_id=None, kind="brief.lint",
                                                   payload={"ok": _bl["ok"], "findings": _bl["findings"][:10]}))
                if not _bl["ok"]:
                    play_v = {**play_v, "verdict": "not-playable", "detail": brief_lint.summarize(_bl),
                              "attributed_unit": "integration_pass"}
                    verdict = "not-playable"
            except Exception as _e:
                print(f"[conductor] brief lint skipped: {_e}")
        if verdict == "playable":
            try:   # a vision model compares screenshots of the built game with the spec (PROSPER_BRIEF_VISION=1)
                from conductor import brief_vision
                if brief_vision.enabled():
                    _brief = f"{plan.spec.one_liner or ''} {plan.spec.description or ''}".strip()
                    _bv = await asyncio.get_running_loop().run_in_executor(
                        None, lambda: brief_vision.check(units_dir, plan.spec.title, _brief, Path(units_dir).parent / "brief_vision"))
                    self.store.append_event(BuildEvent(project_id=plan.spec.id, unit_id=None, kind="brief.vision",
                                                       payload={"ok": _bv["ok"], "match": _bv.get("match"), "notes": _bv.get("notes", [])[:6]}))
                    if _bv["ok"] is False:
                        play_v = {**play_v, "verdict": "not-playable", "detail": brief_vision.summarize(_bv),
                                  "attributed_unit": "integration_pass"}
                        verdict = "not-playable"
            except Exception as _e:
                print(f"[conductor] brief vision skipped: {_e}")
        return play_v, verdict

    async def _rescue(self, plan, reason: str) -> bool:
        """Last chance before a browser build is failed: whatever stage gave up (units never approved, entry-point regen
        rounds spent, a merge that produced no game), boot what was built and hand it to Jules with a capped budget
        (PROSPER_RESCUE_ROUNDS, default 3; PROSPER_RESCUE_MINUTES, default 60). True when the real play gate and the
        brief gates then pass; the caller fails the build as before otherwise. Once per project per server lifetime;
        PROSPER_RESCUE=0 turns it off."""
        pid = plan.spec.id
        platform = (plan.spec.platform or "phaser+js").lower()
        if os.environ.get("PROSPER_RESCUE", "1") == "0" or not any(t in platform for t in ("phaser", "javascript", "js", "three")):
            return False
        done = getattr(self, "_rescued", set())
        self._rescued = done
        if pid in done:
            return False
        done.add(pid)
        units_dir = self.workspace / "projects" / pid / "units"
        if not units_dir.is_dir():
            return False
        print(f"[conductor] 🛟 rescue: {pid} is about to fail ({reason}); handing what was built to Jules")
        self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="rescue.start", payload={"reason": reason}))
        try:
            for _stale in (".merge_failed", "__MERGE_MANIFEST__.json"):
                (units_dir / _stale).unlink(missing_ok=True)
            self._ensure_browser_entrypoint(pid, units_dir, platform)
            fam = self._family(plan)
            scenes = units_dir / "scenes.json"
            play_v = self._verify_browser_playable(pid, units_dir, platform, str(scenes) if scenes.is_file() else None,
                                                   family=fam) or {}
            verdict = play_v.get("verdict", "not-run")
            if verdict in ("not-run", "no-run"):
                print(f"[conductor] rescue: the play gate could not run for {pid}; not rescuing")
                return False
            if verdict != "playable":
                from conductor import repair_agent as _ra
                if not _ra.enabled():
                    return False
                ev = {**play_v, "detail": f"BUILD STOPPED EARLY: {reason}. {play_v.get('detail', '')}",
                      "_budget_rounds": int(os.environ.get("PROSPER_RESCUE_ROUNDS", "3")),
                      "_budget_minutes": int(os.environ.get("PROSPER_RESCUE_MINUTES", "60"))}
                self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="repair.start",
                                                   payload={"verdict": verdict, "rescue": True}))
                fixed = await asyncio.to_thread(_ra.run_repair, self, plan, units_dir, platform, fam, ev)
                if not fixed:
                    self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="repair.done",
                                                       payload={"repaired": False, "verdict": verdict, "rescue": True}))
                    print(f"[conductor] rescue: Jules could not repair {pid}")
                    return False
                for _stale in (".merge_failed", "__MERGE_MANIFEST__.json"):
                    (units_dir / _stale).unlink(missing_ok=True)
                self._ensure_browser_entrypoint(pid, units_dir, platform)
                play_v = {**(self._verify_browser_playable(pid, units_dir, platform,
                                                         str(scenes) if scenes.is_file() else None, family=fam) or {}),
                          "repaired": True, "repair_rounds": fixed.get("repair_rounds"), "rescue": True}
                verdict = play_v.get("verdict", "not-run")
                self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="repair.done", payload={
                    "repaired": verdict == "playable", "verdict": verdict, "rounds": fixed.get("repair_rounds"), "rescue": True}))
            play_v, verdict = await self._brief_gates(plan, units_dir, play_v, verdict)
            self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="browser.play", payload={**play_v, "rescue": True}))
            if verdict != "playable":
                print(f"[conductor] rescue: {pid} still {verdict} after Jules")
                return False
            print(f"[conductor] 🛟 rescue held: {pid} is playable")
            if play_v.get("look_fix"):
                # a rescued build gets the same look pass as any other playable one (run 4: two rescued builds used none of the shop's models)
                await self._look_pass(plan, units_dir, platform, play_v)
            self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="build.completed",
                                               payload={"rescued": True, "reason": reason}))
            return True
        except Exception as e:
            print(f"[conductor] rescue skipped for {pid}: {type(e).__name__}: {e}")
            return False

    async def _look_pass(self, plan, units_dir, platform: str, play_v: Dict[str, Any]) -> Dict[str, Any]:
        """One pass by the repair agent on the looks of a build that already plays (unused shop models, a poor
        picture). The agent works in a copy and only a copy that still passes the play gate comes back; the build is
        also kept aside and put back if the real gate then disagrees. Once per project. Returns the play verdict to use."""
        pid = plan.spec.id
        seen = getattr(self, "_look_passes", set())
        self._look_passes = seen
        if pid in seen:
            return play_v
        seen.add(pid)
        import shutil
        from conductor import repair_agent as _ra, web3d_play
        if not _ra.enabled():
            return play_v
        before = [m["name"] for m in web3d_play.unused_models(play_v.get("models"))]
        _score = lambda v: ((v.get("visual") or {}).get("vlm") or {}).get("score")
        self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="look.start", payload={
            "unused_models": before, "vision_score": _score(play_v), "detail": play_v["look_fix"][:1500]}))
        keep = Path(units_dir).parent / "units.prelook"
        try:
            shutil.rmtree(keep, ignore_errors=True)
            shutil.copytree(units_dir, keep, symlinks=True)
            ask = {**play_v, "verdict": "not-playable", "gate_verdict": "ugly-look", "detail": play_v["look_fix"],
                   "_look": {"unused": before, "vision": _score(play_v)},
                   "_budget_minutes": int(os.environ.get("PROSPER_LOOK_PASS_MINUTES", "45"))}
            fam = self._family(plan)
            fixed = await asyncio.to_thread(_ra.run_repair, self, plan, units_dir, platform, fam, ask)
            if not fixed:
                self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="look.done", payload={"changed": False, "why": "no passing rework"}))
                return play_v
            for _stale in (".merge_failed", "__MERGE_MANIFEST__.json"):
                (units_dir / _stale).unlink(missing_ok=True)
            self._ensure_browser_entrypoint(pid, units_dir, platform)
            scenes = units_dir / "scenes.json"
            again = self._verify_browser_playable(pid, units_dir, platform, str(scenes) if scenes.is_file() else None, family=fam) or {}
            if again.get("verdict") != "playable":
                shutil.rmtree(units_dir, ignore_errors=True)
                shutil.copytree(keep, units_dir, symlinks=True)
                self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="look.done", payload={
                    "changed": False, "why": f"rework did not pass the real gate ({again.get('verdict')}); build put back"}))
                return play_v
            after = [m["name"] for m in web3d_play.unused_models(again.get("models"))]
            self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="look.done", payload={
                "changed": True, "unused_before": before, "unused_after": after, "vision_before": _score(play_v),
                "vision_after": _score(again), "files": fixed.get("repair_files")}))
            self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="browser.play", payload=again))
            print(f"[conductor] look pass for {pid}: unused models {len(before)} -> {len(after)}, vision {_score(play_v)} -> {_score(again)}")
            return again
        except Exception as e:
            print(f"[conductor] look pass skipped for {pid}: {e}")
            if keep.is_dir() and not (Path(units_dir) / "index.html").is_file():
                shutil.rmtree(units_dir, ignore_errors=True)
                shutil.copytree(keep, units_dir, symlinks=True)
            return play_v

    async def _try_repair(self, plan, units_dir, platform: str, play_v: Dict[str, Any],
                          verdict: str) -> tuple:
        """Run Jules, the repair agent, on a failed play gate. Returns (play_v, verdict):
        the re-gated real build when the repair held, else the original ones.
        At most two repair runs per project per server lifetime."""
        pid = plan.spec.id
        tries = getattr(self, "_repair_tries", {})
        self._repair_tries = tries
        # Regenerate first when the compiler already names the unit at fault: a unit regen takes about a minute on
        # the fast provider, a repair round 10-25 minutes (T7: five repair rounds, arena_world's type errors never
        # went to its owner). The next failure with the same owner goes to the repair agent as before.
        _owner = None if play_v.get("boot_missing") else play_v.get("ts_owner")
        if _owner and os.environ.get("PROSPER_REGEN_BEFORE_REPAIR", "1") != "0":
            _seen = getattr(self, "_regen_first", set())
            self._regen_first = _seen
            if (pid, _owner) not in _seen:
                _seen.add((pid, _owner))
                print(f"[conductor] regen-first: sending {pid} to its owner '{_owner}' before the repair agent")
                return play_v, verdict
        # Quick fix before the agent: the stack trace usually names the one file at fault, and a one-file patch takes seconds where the
        # agent takes 17-25 minutes (Match3, Survivors). If the real gate still fails, the file goes back as it was and the agent starts.
        if os.environ.get("PROSPER_QUICKFIX", "1") != "0":
            _qf_seen = getattr(self, "_quickfix_tries", set())
            self._quickfix_tries = _qf_seen
            if pid not in _qf_seen:
                _qf_seen.add(pid)
                try:
                    from conductor import quickfix as _qf, patcher as _patcher
                    from core.llm import llm_call as _llm_qf, CURRENT_UNIT as _CUR_QF
                    _tk = _CUR_QF.set("quickfix")
                    try:
                        def _regate():
                            for _stale in (".merge_failed", "__MERGE_MANIFEST__.json"):
                                (units_dir / _stale).unlink(missing_ok=True)
                            self._ensure_browser_entrypoint(pid, units_dir, platform)
                            _scn = units_dir / "scenes.json"
                            return self._verify_browser_playable(pid, units_dir, platform, str(_scn) if _scn.is_file() else None,
                                                                 family=self._family(plan)) or {}
                        _res = await _qf.iterate(units_dir, play_v, _regate, _llm_qf, _patcher.patch_files,
                                                 max_rounds=int(os.environ.get("PROSPER_QUICKFIX_ROUNDS", "4")),
                                                 log=lambda r, fs, v: print(f"[conductor] ⚡ quick fix round {r} for {pid}: {', '.join(fs)} -> {v}"))
                    finally:
                        _CUR_QF.reset(_tk)
                    if _res["rounds"]:
                        self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="repair.quickfix", payload={
                            "rounds": _res["rounds"], "files": _res["files"], "errors": _res["errors"], "verdict": _res["verdict"]}))
                    if _res["verdict"] == "playable":
                        print(f"[conductor] ⚡ quick fix held: {pid} {verdict} -> playable after {_res['rounds']} round(s), no repair agent needed")
                        return {**_res["play"], "repaired": True, "repair_rounds": 0, "repair_files": _res["files"],
                                "repair_failure": (_res["errors"] or [""])[0]}, "playable"
                    if _res.get("improved"):
                        print(f"[conductor] ⚡ quick fix cleared the first error for {pid} ({', '.join(_res['files'])}) but the gate now says {_res['verdict']}; "
                              f"keeping the patch, the repair agent takes the new failure")
                        play_v, verdict = _res["play"], _res["verdict"]
                    elif _res["rounds"]:
                        print(f"[conductor] ⚡ quick fix did not clear the gate after {_res['rounds']} round(s) ({_res['verdict']}); files restored, calling the repair agent")
                        for _stale in (".merge_failed", "__MERGE_MANIFEST__.json"):
                            (units_dir / _stale).unlink(missing_ok=True)
                        self._ensure_browser_entrypoint(pid, units_dir, platform)
                except Exception as _qf_e:
                    print(f"[conductor] quick fix skipped for {pid}: {_qf_e}")
        try:
            import importlib
            from conductor import repair_agent as _ra
            _ra = importlib.reload(_ra)  # Jules upgrades apply without a server restart
            if not _ra.enabled() or tries.get(pid, 0) >= 2:
                return play_v, verdict
            tries[pid] = tries.get(pid, 0) + 1
            fam = self._family(plan)
            self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="repair.start",
                                               payload={"verdict": verdict, "attempt": tries[pid]}))
            fixed = await asyncio.to_thread(_ra.run_repair, self, plan, units_dir, platform, fam, play_v)
            if not fixed:
                self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="repair.done",
                                                   payload={"repaired": False, "verdict": verdict}))
                return play_v, verdict
            # The fix landed in the real build: merge and gate THAT, not the copy.
            for _stale in (".merge_failed", "__MERGE_MANIFEST__.json"):
                (units_dir / _stale).unlink(missing_ok=True)
            self._ensure_browser_entrypoint(pid, units_dir, platform)
            scenes = units_dir / "scenes.json"
            again = self._verify_browser_playable(pid, units_dir, platform,
                                                  str(scenes) if scenes.is_file() else None, family=fam) or {}
            again = {**again, "repaired": True, "repair_rounds": fixed.get("repair_rounds"),
                     "repair_files": fixed.get("repair_files"), "repair_failure": fixed.get("repair_failure")}
            self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="repair.done", payload={
                "repaired": again.get("verdict") == "playable", "verdict": again.get("verdict"),
                "rounds": fixed.get("repair_rounds"), "files": fixed.get("repair_files"),
                "failure": fixed.get("repair_failure")}))
            self.store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="browser.play", payload=again))
            print(f"[conductor] 🛠 Jules: {pid} {verdict} -> {again.get('verdict')}")
            return again, again.get("verdict", "not-run")
        except Exception as e:
            print(f"[conductor] Jules skipped for {pid}: {e}")
            return play_v, verdict

    def _ensure_browser_entrypoint(self, pid: str, units_dir, platform: str) -> None:
        self._ensure_browser_entrypoint_impl(pid, units_dir, platform)
        # three.js builds the model wrote get the templates' sky, fog, sun, shadows and tone mapping (look3d)
        if units_dir and "three" in (platform or "").lower():
            try:
                from conductor import look3d
                _plan = self.store.get_plan(pid) if getattr(self, "store", None) else None
                _brief = f"{_plan.spec.title}. {_plan.spec.description}" if _plan else ""
                if look3d.inject(units_dir, _brief):
                    print(f"[conductor] look3d: template lighting added ({pid})")
            except Exception as e:
                print(f"[conductor] look3d skipped: {e}")
            try:
                from conductor import model_shop
                if model_shop.inject(Path(units_dir)):
                    print(f"[conductor] model shop: models loaded into the page ({pid})")
            except Exception as e:
                print(f"[conductor] model shop inject skipped: {e}")

    def _ensure_browser_entrypoint_impl(self, pid: str, units_dir, platform: str) -> None:
        """Synthesize (or repair) a browser-native boot entrypoint for Phaser/JS
        builds produced through the /api/conductor path: root index.html +
        ES import map + phaser-shim.js, written next to the units on disk so
        /files/play and the download ZIP can serve it.  See the GameSystemMerger
        note in core/game_system_merger.py for the full rationale."""
        if not units_dir or not units_dir.is_dir():
            return
        is_js = any(tok in platform for tok in ("phaser", "javascript", "js"))
        if not is_js:
            return
        # Collect the merged file tree over all units (paths namespaced by unit
        # id so the synthesized index.html can reference them as relative URLs).
        tree: Dict[str, str] = {}
        for unit_dir in units_dir.iterdir():
            if not unit_dir.is_dir():
                continue
            for p in unit_dir.rglob("*"):
                if not p.is_file() or "__pycache__" in str(p):
                    continue
                try:
                    if p.stat().st_size > 300_000:
                        continue
                    rel = f"{unit_dir.name}/{p.relative_to(unit_dir).as_posix()}"
                    tree[rel] = p.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    continue
        if not tree:
            return
        # Repair sibling-unit imports that name the WRONG directory before
        # attempting to bundle (observed: integration_pass wrote
        # '../player/PlayerController' instead of the real
        # '../player_controller/PlayerController' — esbuild then fails to
        # bundle the real integration boot with 5 unresolved imports, and
        # the entrypoint synthesis below silently falls back to a DIFFERENT
        # unit's own isolated per-unit test scene as if it were the whole
        # game). _fix_imports already matches a broken relative import
        # against the real tree by basename, but this /api/conductor code
        # path never called it — only GameSystemMerger.merge() did, and the
        # conductor build path here never went through that method.
        try:
            from core.game_system_merger import _fix_imports
            tree = dict(_fix_imports(dict(tree), platform))
        except Exception:
            pass
        try:
            from core.game_system_merger import _ensure_phaser_entrypoint
            fixed = _ensure_phaser_entrypoint(dict(tree), pid, platform)
        except Exception:
            return
        # Rewrite dangling/CDN this.load.* asset paths to the real downloaded
        # files (asset_manifest/assets/downloaded/**). Same pass the merger
        # runs — this is the /api/conductor code path, which never goes
        # through merger.merge().
        try:
            from core.game_system_merger import _wire_bundle_assets
            fixed = _wire_bundle_assets(dict(fixed))
        except Exception:
            pass
        # Write back new/changed files (including the root index.html directly
        # into units_dir so a static server serves the game from the root).
        for path, content in fixed.items():
            if path in tree and tree[path] == content:
                continue  # unchanged
            target = units_dir / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        # Introspect the merged boot: if it is the pipeline recovery boot (the
        # generated frontend did not play as authored — dropped scene modules /
        # a boot that never reaches gameplay), record the boot we ACTUALLY serve
        # so downstream callers (scenes.json / the verifier) report the real
        # scene keys + engine instead of the declared ones the generator failed
        # to deliver.  ### FALKBACK-MARKER-FILE ###
        try:
            from core.game_system_merger import _is_fallback_boot
            merged_main = units_dir / "main.js"
            if merged_main.is_file():
                fb = _is_fallback_boot(merged_main.read_text(encoding="utf-8"))
                if fb:
                    (units_dir / ".fb_boot").write_text(
                        json.dumps({
                            "boot": fb[0],
                            "engine": "phaser",
                            "scenes": [{"key": k, "transitions_to": [],
                                        "api_deps": []} for k in fb],
                        }),
                        encoding="utf-8",
                    )
        except Exception:
            pass
        # ── STALE-MARKER CLEANUP (the 336eda3d three.js fix) ──────────────────
        # A PREVIOUS failed merge leaves __MERGE_MANIFEST__.json + .merge_failed
        # on disk. This round's synthesis just wrote a REAL bundle (no manifest
        # in `fixed`, main.js is not the diagnostic stub) — the old markers no
        # longer describe this tree. Delete them, or post-merge verification
        # blocks a build that actually succeeded.
        try:
            _new_manifest = fixed.get("__MERGE_MANIFEST__.json")
            _new_main = fixed.get("main.js")
            _real_bundle = (
                _new_main is not None
                and "PROSPER MERGE FAILED" not in _new_main
                and not (_new_manifest and "MERGE_FAILED" in _new_manifest)
            )
            if _real_bundle:
                for _stale in ("__MERGE_MANIFEST__.json", ".merge_failed"):
                    _sp = units_dir / _stale
                    if _sp.is_file():
                        _sp.unlink()
                        print(f"[conductor] 🧹 removed stale {_stale} (re-merge "
                              f"produced a real bundle for {pid})")
        except Exception:
            pass
        # ── PHASE 1: surface MERGE_FAILED (a merger that refused to fabricate). ──
        # If the merger wrote a manifest with outcome MERGE_FAILED, the merged
        # main.js is a diagnostic stub, not the user's game. Record a clear
        # marker + the reason so post-merge verification short-circuits with a
        # MERGE_FAILED verdict instead of judging a non-game as playable.
        manifest_path = units_dir / "__MERGE_MANIFEST__.json"
        if manifest_path.is_file():
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                if manifest.get("outcome") == "MERGE_FAILED":
                    reason = manifest.get("reason", "unknown")
                    print(f"[conductor] ⛔ MERGE_FAILED for {pid}: {reason} — refusing to judge a "
                          f"non-game as playable; build must regenerate the failing units.")
                    (units_dir / ".merge_failed").write_text(
                        json.dumps({"outcome": "MERGE_FAILED", "reason": reason}),
                        encoding="utf-8",
                    )
            except Exception:
                pass

    @staticmethod
    def _godot_owner_units(project_dir, plan, text: str) -> list:
        """Units that own the scripts/scenes a Godot play-gate error names. Scripts live at
        res://scripts/<unit>/, scenes were promoted to res://scenes/<name>.tscn (the owner is
        whichever unit still holds a file of that name); a scene nobody ships goes to the unit
        whose id shares a word with it (level_01 -> level_system)."""
        import re as _re
        from pathlib import Path as _P
        known = [u.id for u in plan.units]
        owners: list = []

        def _add(uid):
            if uid in known and uid not in owners:
                owners.append(uid)

        for m in _re.finditer(r"res://scripts/([^/\s\"']+)/", text):
            _add(m.group(1))
        # node paths in engine messages: /root/Main/Game/<unit>/<node>
        for m in _re.finditer(r"/Game/([A-Za-z0-9_\-]+)/", text):
            _add(m.group(1))
        # "look_at() failed", "set_scale() failed": an engine call named in the message. The unit whose
        # scripts make that call owns the defect (G7: look_at in core_gameplay, blamed on integration_pass).
        for m in _re.finditer(r"\b([a-z][a-z_0-9]{2,})\(\)\s+failed", text):
            call = _re.compile(r"\b" + _re.escape(m.group(1)) + r"\s*\(")
            for uid in known:
                if uid == "integration_pass" or not (_P(project_dir) / uid).is_dir():
                    continue
                if any(call.search(g.read_text(encoding="utf-8", errors="replace"))
                       for g in (_P(project_dir) / uid).rglob("*.gd")):
                    _add(uid)
        if "never left its first screen" in text:      # the menu flow owns starting the game
            for uid in known:
                if _re.search(r"ui|menu|flow|screen", uid) and uid != "integration_pass":
                    _add(uid)
        try:
            from core import godot_scenes as _gscn
            _man = _gscn.manifest(plan.units, getattr(plan, "frontend_plan", None))
        except Exception:
            _man = {}
        for m in _re.finditer(r"res://scenes/([\w\-]+)\.tscn", text):
            name = m.group(1)
            if name in _man:                    # a required scene has exactly one owner
                _add(_man[name])
                continue
            holder = next((u for u in known if u != "integration_pass"
                           and any((_P(project_dir) / u).rglob(f"{name}.tscn"))), None)
            if holder:
                _add(holder)
                continue
            words = {w for w in _re.split(r"[_\-\d]+", name) if len(w) > 2}
            hit = [u for u in known if u != "integration_pass"
                   and words & {w for w in _re.split(r"[_\-]+", u) if len(w) > 2}]
            for u in hit:
                _add(u)
            if not hit:
                _add("integration_pass")   # nobody plausibly owns this scene: the integrator must
        return owners

    def _promote_godot_root(self, pid: str, units_dir, platform: str) -> None:
        """Promote integration_pass's synthesized Godot entry points flat into
        the units/ archive root so the project is actually runnable (res:// root).

        The bulk of the build lives under `units/<unit>/...`, and Godot resolves
        entry points (project.godot / run/main_scene -> Main.tscn / autoload
        main.gd) ONLY from the flat project root — a `project.godot` nested in
        `units/integration_pass/` is invisible to the engine. `_check_project_
        completeness` validates `units/` itself and (with the flat-root fix)
        now requires a direct-child entry point; if it is missing, this promotion
        installs it so the gate can verify the runnable archive, not a nested
        orphan.

        Gameplay system scripts stay namespaced under their unit folders (the
        entry points reference them via res:// when wired). This step does not
        fail the build — it exists so the playability gate judges the REAL game.
        """
        if not units_dir or not units_dir.is_dir():
            return
        _plat = (platform or "").lower()
        if not any(tok in _plat for tok in ("godot", "gdscript")):
            return
        try:
            from pathlib import Path
            import shutil as _shutil
            _src = units_dir / "integration_pass"
            from core import godot_wirer as _gw
            _synth = (("project.godot", self._godot_project_godot()),
                      ("main.gd", self._godot_main_gd()),
                      ("Main.tscn", self._godot_main_tscn()))
            _placed = []
            for rel, body in _synth:
                _target = units_dir / rel
                # This step runs AFTER the wirer, so it must not undo it. The wirer
                # writes a Main.tscn that mounts the assembled game root and a
                # project.godot carrying the input map and the units' autoloads;
                # rewriting both from the bare template left an empty scene as the
                # main scene (Lantern Hopper: one flat colour on screen).
                if rel == "project.godot" and _target.is_file() and "run/main_scene" in \
                        _target.read_text(encoding="utf-8", errors="replace"):
                    continue
                if rel == "main.gd" and _target.is_file():
                    continue
                if rel == "Main.tscn" and (units_dir / "game_root.gd").is_file():
                    body = _gw.main_scene_source()
                _target.write_text(body, encoding="utf-8")
                _placed.append(str(_target.relative_to(units_dir)))
            # Whatever project.godot we now have gets the autoloads the units declared
            # and the default input map, however many times this step runs.
            _gw.register_autoloads(units_dir)
            _gw._ensure_input_map(units_dir)
            try:
                # Mirror the .tscn's sibling references instead of relying on
                # auto-synthesis alone — copy any ext_resource-relative scenes
                # the integration unit produced next to the entry points.
                for _cand in _src.rglob("*.tscn") if _src.is_dir() else []:
                    _rel = _cand.relative_to(_src)
                    if _rel.name == "Main.tscn":
                        continue
                    _dst = units_dir / _rel
                    _dst.parent.mkdir(parents=True, exist_ok=True)
                    _shutil.copyfile(_cand, _dst)
            except Exception:
                pass
            print(f"[conductor] 🧬 Godot (project {pid}): promoted entry points "
                  f"flat to archive root: {', '.join(_placed)}")
        except Exception as _promo_e:
            print(f"[conductor] ⚠️  Godot root promotion skipped for {pid}: {_promo_e}")

    @staticmethod
    def _godot_project_godot() -> str:
        """Deterministic Godot 4 project.godot — shared single source of truth
        lives in conductor.builder; importing it keeps promotion and the
        builder's own synthesis byte-identical (a playable game always)."""
        from conductor.builder import _godot_project_godot as _g
        return _g()

    @staticmethod
    def _godot_main_gd() -> str:
        from conductor.builder import _godot_main_gd as _g
        return _g()

    @staticmethod
    def _godot_main_tscn() -> str:
        from conductor.builder import _godot_main_tscn as _g
        return _g()

    # ── Scene-graph contract emission (Task 36/37) ────────────────────────────
    @staticmethod
    def _scenes_from_tree(units_dir) -> Optional[List[str]]:
        """Derive the real scene keys the shipped game actually registers.

        Reality-first: the plan's DECLARED scene names (frontend_plan) frequently
        differ from the scene keys the frontend generator emits (declared
        main_menu/settings vs emitted BootScene/GameScene). The browser gate
        compares the reached scene to the contract, so the contract must reflect
        what the shipped boot ships, or a playable build is misjudged as
        scene-mismatch.

        Scans the merged tree's bundled main.js (preferred) then any TS roots for
        Phaser scene-key registrations: `super('Key')` in a Scene subclass and
        `scene: [A, B]` in the Game config. Returns the ordered unique keys, or
        None if none found.
        """
        js_files: List[str] = []
        try:
            main = units_dir / "main.js"
            if main.is_file():
                js_files.append(main.read_text(encoding="utf-8", errors="replace"))
            for p in units_dir.rglob("*.ts"):
                if "src" in p.parts or p.name == "main.ts":
                    js_files.append(p.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            pass
        keys: List[str] = []
        for code in js_files:
            # Only Scene subclasses register scenes (ccaa31ff: WoodBlock's
            # super('wood') made 'wood' and 'stone' scenes, and the object form
            # super({ key: 'game' }) of the real game scene was missed).
            for cm in re.finditer(r"\bclass(?:\s+[\w$]+)?\s+extends\s+([\w.$]+)\s*\{", code):
                if not re.search(r"Scene\d*$", cm.group(1)):
                    continue
                sk = re.search(r"super\(\s*(?:\{\s*key\s*:\s*)?['\"]([A-Za-z0-9_]+)['\"]",
                               code[cm.end():cm.end() + 4000])
                if sk:
                    keys.append(sk.group(1))
            keys += re.findall(
                r"scene\s*:\s*\[\s*([^\]\n]+?)\]", code, re.S)
        # Flatten scene: [BootScene, GameScene] name lists -> keys
        flat: List[str] = []
        for seg in keys:
            if not seg:
                continue
            if seg and not re.match(r"^[A-Za-z0-9_]+$", seg):
                # The merger's inline step-wrapper classes call
                # this.sys.emit('step', ...) inside the scene list; an event
                # name is not a scene key (a80199bd's contract gained 'step').
                seg = re.sub(r"""\.(?:emit|on|once|off)\(\s*['"][^'"]*['"]""", "", seg)
                flat += re.findall(r"['\"]([A-Za-z0-9_]+)['\"]", seg)
            else:
                flat.append(seg)
        ordered = list(dict.fromkeys(flat))
        # Drop the generic engine 'boot'/'BootScene' placeholder if present so the
        # contract's first entry is a real gameplay scene and the gate's
        # "reached non-boot" logic sees a meaningful boot.
        if ordered:
            return ordered
        return None

    def _emit_scenes_contract(self, plan: ProjectPlan, units_dir) -> Optional[str]:
        """Write scenes.json (the frontend scene-DAG contract) into the merged
        tree so frontend units, the L1 scene_flow check and the browser
        verifier all read from the same declared scene inventory.

        Returns the on-disk contract path (for the verifier env), or None if the
        plan carries no frontend_plan / the tree is absent.
        """
        fp = getattr(plan, "frontend_plan", None)
        if not fp or not fp.get("scenes"):
            return None
        if not units_dir or not units_dir.is_dir():
            return None
        try:
            # Derive the contract from what the merged tree ACTUALLY ships so it
            # never disagrees with the game the gate boots. Two cases:
            #   1. Recovery boot (.fb_boot) — written by _ensure_browser_entrypoint
            #      when the merger substituted the self-playing fallback.
            #   2. Real boot — the frontend bundled successfully; the plan's
            #      DECLARED scene names (from frontend_plan) often differ from the
            #      scene keys the generator actually emitted (e.g. declared
            #      main_menu/settings vs shipped BootScene/GameScene). If we keep
            #      the declared plan, the browser gate reports scene-mismatch on a
            #      perfectly playable build. So derive the real scene keys from the
            #      shipped boot and supersede the plan (reality-first).
            real = None
            marker = units_dir / ".fb_boot"
            if marker.is_file():
                try:
                    real = json.loads(marker.read_text(encoding="utf-8"))
                except Exception as exc:
                    print(f"[conductor] fallback marker unreadable (non-blocking): {exc}")
            else:
                # Real boot: introspect the shipped main.js / bundled scene registrations.
                try:
                    scenes = ConductorService._scenes_from_tree(units_dir)
                    if scenes:
                        real = {
                            "boot": scenes[0],
                            "engine": "phaser",
                            "scale": "small",
                            "scenes": [{"key": k, "transitions_to": [], "api_deps": []}
                                       for k in scenes],
                        }
                except Exception as exc:
                    print(f"[conductor] real-boot scene introspection failed "
                          f"(non-blocking): {exc}")
            if real:
                real["schema"] = "prosper/frontend-plan/v1"
                target = units_dir / "scenes.json"
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps(real, indent=2), encoding="utf-8")
                print(f"[conductor] scenes.json superseded by shipped-boot reality "
                      f"(engine={real.get('engine')}, boot={real.get('boot')}, "
                      f"scenes={[s.get('key') for s in real.get('scenes', [])]})")
                return str(target)
            from core.scene_planner import build_scenes_json
            contract = build_scenes_json(fp)
            target = units_dir / "scenes.json"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(contract, indent=2), encoding="utf-8")
            return str(target)
        except Exception as exc:
            print(f"[conductor] scenes.json emission skipped (non-blocking): {exc}")
            return None

    # ── Phase 3: real backend bring-up for the multi-service session gate ──
    def _backend_bringup(self, units_dir) -> Tuple[list, list]:
        """Discover backend apps (app.py/main.py) under the merged tree and boot
        each with uvicorn on a DYNAMIC port. Writes backend.json into the served
        tree so the frontend + verifier can discover real service URLs (replaces
        the static-only serve of §1.20 where API calls would 404).

        Returns (procs, envs): the uvicorn processes to keep alive and the list
        of {name, port, base} service descriptors. Best-effort: any boot failure
        for one service is logged and the rest continue; if NONE boot, returns
        ([], []). Caller MUST terminate procs on every exit path."""
        import socket as _socket, subprocess as _subproc, glob as _glob, time as _time
        from pathlib import Path as _Path
        procs, services = [], []
        try:
            apps = []
            for p in sorted(_Path(units_dir).rglob("**/app.py")) + sorted(_Path(units_dir).rglob("**/main.py")):
                if "__pycache__" not in str(p):
                    apps.append(p)
            if not apps:
                print("[conductor] phase3: no backend apps found — nothing to bring up")
                return [], []
            # Take one app per top-level service unit (avoid re-booting nested mains).
            seen = set()
            chosen = []
            for p in apps:
                rel = p.relative_to(units_dir)
                parts = rel.parts
                svc = parts[0] if parts else "?"
                if svc in seen:
                    continue
                seen.add(svc)
                chosen.append((svc, p))
            for svc, app_path in chosen[:6]:  # cap services to keep the gate bounded
                try:
                    port = 0
                    s = _socket.socket()
                    s.bind(("127.0.0.1", 0))
                    port = s.getsockname()[1]
                    s.close()
                    app_dir = str(app_path.parent)
                    module = f"{app_path.stem}:app"  # uvicorn 'app:app' (fastapi convention)
                    # Start uvicorn in a subprocess (isolated env, ephemeral jwt/db).
                    env = os.environ.copy()
                    env.setdefault("JWT_SECRET_KEY", "prosper-bringup-ephemeral")
                    env.setdefault("CELARIS_DB_PATH", f"/tmp/celaris_p3_{svc}.db")
                    proc = _subproc.Popen(
                        [sys.executable, "-m", "uvicorn", module, "--host", "127.0.0.1",
                         "--port", str(port), "--log-level", "warning"],
                        cwd=app_dir, env=env,
                        stdout=_subproc.DEVNULL, stderr=_subproc.DEVNULL,
                    )
                    procs.append(proc)
                    services.append({"name": svc, "port": port, "base": f"http://127.0.0.1:{port}"})
                    print(f"[conductor] phase3: {svc} -> uvicorn on :{port}")
                except Exception as e:
                    print(f"[conductor] phase3: failed to boot {svc}: {e}")
            if not services:
                return [], []
            # Write backend.json into the served tree (frontend/vite can discover it).
            backend_manifest = {"services": services}
            try:
                target = _Path(units_dir) / "backend.json"
                target.write_text(json.dumps(backend_manifest, indent=2), encoding="utf-8")
            except Exception as _we:
                print(f"[conductor] phase3: write backend.json skipped: {_we}")
            return procs, services
        except Exception as e:
            print(f"[conductor] phase3 bring-up error: {e}")
            return [], []

    @staticmethod
    def _family(plan) -> str:
        try:
            from conductor.game_families import family_of
            spec = plan.spec
            return family_of(getattr(spec, "genre", ""), getattr(spec, "description", "") or "")
        except Exception:
            return ""

    # 3D verdicts (conductor/web3d_play) in the vocabulary the play-gate machinery already acts on:
    # attribution to a unit, integration_pass regen, the repair agent.
    _WEB3D_VERDICTS = {"playable": "playable", "no-state": "no-boot", "blank-render": "blank-render",
                       "game-error": "game-error", "no-start": "frozen", "no-response": "frozen",
                       "no-world": "not-playable", "no-canvas": "no-boot", "not-run": "not-run",
                       # a shipped add-on that did not install / failed its self-test is a runtime defect the repair agent can fix;
                       # a build over the render budget is not playable as shipped
                       "addon-error": "game-error", "over-budget": "not-playable", "look-changed": "not-playable",
                       "ugly-look": "not-playable"}

    def _verify_threejs_playable(self, pid: str, units_dir, platform: str) -> Optional[Dict[str, Any]]:
        """A three.js build is judged on the state the game reports, not on pixel change: software rendering
        runs 3D at a few frames per second."""
        if not (units_dir / "index.html").exists():
            return None
        from conductor import web3d_play
        r = web3d_play.check(units_dir, keep=units_dir.parent / "web3d_play")
        v = r.get("verdict", "not-run")
        vis = r.get("visual") or {}
        _look_fix = ""
        if v == "playable" and os.environ.get("PROSPER_VISUAL_GATE", "0") == "1":
            # The game plays but looks bad (black, flat, empty), or it drew its cast from boxes while the model shop's
            # models sat unused. It stays playable: the notes go to one look pass (_look_pass), which keeps the
            # build as it is unless the reworked one still passes this gate.
            _unused = web3d_play.unused_models(r.get("models"))
            _d = []
            if _unused:
                _d.append("READY-MADE MODELS NOT USED. The pipeline modelled these and the game drew its own from primitives instead: "
                          + ", ".join(f"'{m['name']}' ({m['role']})" for m in _unused)
                          + ". Where the game creates each of those objects, replace the primitive meshes with "
                          "`(window as any).ProsperModels.make('<name>')` (a THREE.Group: base on y = 0, centred, front +Z) and add it to "
                          "the object's group; keep the object's logic, position and `userData` as they are")
            if vis.get("ok") is False:
                _d.append(f"VISUAL QUALITY {vis.get('score')}/100 (screenshots from the play gate). Fix the look, not the logic: "
                          + " | ".join(vis.get("notes") or []))
            if _d:
                _look_fix = ("THE GAME PLAYS AND MUST KEEP PLAYING. This is a pass on its looks only. " + ". ".join(_d)
                             + ". Do not change game rules, controls, the start flow or `render_game_to_text`.")
        out = {"project_id": pid, "platform": platform, "verdict": self._WEB3D_VERDICTS.get(v, "error"),
               "gate_verdict": v, "detail": r.get("detail", ""), "console_errors": r.get("console_errors"),
               "frames": r.get("frames"), "probe": r.get("probe"), "shots": r.get("shots"), "visual": vis or None}
        if r.get("models"):
            out["models"] = r.get("models")
        if _look_fix:
            out["look_fix"] = _look_fix
        if v in ("no-state", "no-canvas", "no-start"):
            # the bundle may simply never start the game (a nested start(), only test helpers run): say so, with the fix
            try:
                from core.game_system_merger import threejs_boot_diagnosis
                _mj = units_dir / "main.js"
                _why = threejs_boot_diagnosis(_mj.read_text(encoding="utf-8", errors="replace")) if _mj.is_file() else ""
                if _why:
                    out["detail"] = (_why + " | " + (out.get("detail") or ""))[:1800]
                    out["boot_missing"] = True      # the integration unit owns this; the type checker's owner guess must not take the blame
            except Exception as _bd_e:
                print(f"[conductor] boot diagnosis skipped: {_bd_e}")
        if v != "playable":
            # The type checker is evidence, not a gate: types are stripped at bundle time, so a call to a
            # method the class never had only fails at runtime. On a failure it names the exact member and
            # the owning unit, which the stack trace in a bundle often cannot.
            try:
                from conductor import ts_check
                issues = ts_check.check(units_dir)
                if issues:
                    units = {d.name for d in units_dir.iterdir() if d.is_dir()}
                    err_text = " ".join(str(e) for e in (r.get("console_errors") or [])) + " " + str(r.get("detail", ""))
                    hit = next((i for i in issues if i["unit"] in units and
                                any(w in err_text for w in re.findall(r"'(\w+)'", i["message"])[:1])), None)
                    if hit:
                        out["attributed_unit"] = hit["unit"]
                    out["ts_owner"] = ts_check.owner(issues, units)
                    out["ts_issues"] = issues[:30]
                    out["detail"] = (str(out["detail"]) + "\nTYPE ERRORS (these are what crashes at runtime; fix "
                                     "the call or the definition so they agree):\n" + ts_check.summarize(issues)).strip()
            except Exception as e:
                print(f"[conductor] ts_check skipped: {e}")
        # esbuild errors from the merge that produced this build, whether or not tsc found anything
        try:
            from core import game_system_merger as _gsm
            if _gsm.LAST_BUNDLE_ERRORS and out.get("verdict") != "playable":
                out["detail"] = (str(out.get("detail", "")) + "\nBUNDLE ERRORS (esbuild could not build the game entry, which is "
                                 "why it did not boot):\n" + "\n".join(_gsm.LAST_BUNDLE_ERRORS[:6])).strip()
        except Exception:
            pass
        return out

    def _verify_browser_playable(self, pid: str, units_dir, platform: str,
                                 scenes_path: Optional[str] = None,
                                 family: str = "") -> Optional[Dict[str, Any]]:
        """Boot the merged tree in a headless browser and check the game
        TRANSITIONS to a gameplay state (not just boots to a loading screen).

        A Phaser build whose only scene is the placeholder BootScene (shows
        'Loading...', logs, never calls scene.start) passes every boot check yet
        cannot be played.  This gate distinguishes boot from playable.

        `scenes_path` optionally points at the emitted scenes.json (the scene-DAG
        contract); when present its boot + target scenes are exported to the
        verifier's env and reported in the verdict so the walk is scene-graph-aware.

        Returns the verdict dict, or None if the platform isn't browser-native
        (no Phaser/JS) or the browser harness is unavailable (non-fatal).
        """
        is_js = any(tok in platform for tok in ("phaser", "javascript", "js"))
        if not is_js or not units_dir or not units_dir.is_dir():
            return None
        if "three" in (platform or "").lower():
            return self._verify_threejs_playable(pid, units_dir, platform)
        if not (units_dir / "index.html").exists():
            return None
        verdict: Dict[str, Any] = {"project_id": pid, "platform": platform, "verdict": "not-run"}
        import json as _json
        import socket as _socket
        import subprocess as _subprocess
        from pathlib import Path as _Path

        # 1. Local static server over the merged tree (Python http.server: no
        #    Flask/FastAPI dependency, serves index.html + assets as-is).
        port = 0
        srv = None
        proc = None
        try:
            try:
                srv = _socket.socket()
                srv.bind(("127.0.0.1", 0))
                port = srv.getsockname()[1]
                srv.close()
            except Exception:
                port = 0
            base = "http://127.0.0.1:%d" % port
            # http.server binds a fixed port via CLI; use a tiny inline server.
            # Serve from an RESOLVED absolute root (SimpleHTTPRequestHandler
            # resolves docroot-relative paths against the process cwd, so a
            # relative units_dir would 404).
            proc = _subprocess.Popen(
                [sys.executable, "-c", _STATIC_SRV_SCRIPT, str(_Path(units_dir).resolve()), str(port)],
                stdout=_subprocess.DEVNULL, stderr=_subprocess.DEVNULL,
            )
            # wait for it to listen
            import time as _time
            for _i in range(30):
                try:
                    import urllib.request
                    urllib.request.urlopen(base + "/index.html", timeout=1)
                    break
                except Exception:
                    _time.sleep(0.2)

            # 2. Run the Node.js Playwright "actually plays" verifier.
            script = _Path(__file__).resolve().parent.parent / "scripts" / "verify-play.cjs"
            if not script.exists():
                verdict["verdict"] = "not-run"
                verdict["detail"] = f"verifier script missing: {script}"
                return verdict
            env = os.environ.copy()
            env["BASE"] = base
            # Asset layer: lets verify-play.cjs read asset_manifest's
            # manifest.json to know which downloaded files the game must use.
            env["UNITS_DIR"] = str(_Path(units_dir).resolve())
            # Core-loop family picks the gate's gameplay probe (a shooter is
            # checked for shots landing, a platformer for pickups).
            env["GAME_FAMILY"] = family or ""
            # scripts/verify-play.cjs `require`s playwright, but this repo has no
            # local node_modules — the package only exists in npm's GLOBAL store.
            # A bare `node script.js` subprocess only searches node_modules
            # directories up the script's own path plus $NODE_PATH, so without this
            # it fails immediately with MODULE_NOT_FOUND (writing to stderr, which
            # this function doesn't capture into `detail`) and every build was
            # hard-failing as "not-playable ()" regardless of the actual bundle.
            # Discover the global root at runtime rather than hardcoding a path.
            try:
                _npm_root = _subprocess.run(
                    ["npm", "root", "-g"], capture_output=True, text=True, timeout=10,
                ).stdout.strip()
            except Exception:
                _npm_root = ""
            if _npm_root:
                _existing_node_path = env.get("NODE_PATH", "")
                env["NODE_PATH"] = (
                    _npm_root if not _existing_node_path
                    else _npm_root + os.pathsep + _existing_node_path
                )
            # Phase 3: bring up real backends and give the verifier their URLs so the
            # frontend's API calls hit a real service instead of 404ing on the static
            # server (§1.20). backend.json written into the tree lets the frontend read
            # its service base URLs at runtime.
            _backend_procs = []
            show_backends = None
            if any(tok in platform for tok in ("phaser", "javascript", "js")):
                _backend_procs, _backend_services = self._backend_bringup(units_dir)
                if _backend_services:
                    env["BACKEND_BASES"] = ",".join(s["base"] for s in _backend_services)
                    try:
                        env["BACKEND_JSON"] = str(_Path(units_dir) / "backend.json")
                    except Exception:
                        pass
                    show_backends = ",".join(s["name"] for s in _backend_services)
                    print(f"[conductor] phase3: browser gate with real backends up: {show_backends}")
            else:
                _backend_services = []
            if scenes_path and os.path.isfile(scenes_path):
                try:
                    env["SCENES_JSON"] = scenes_path
                except Exception:
                    pass
            r = _subprocess.run(
                ["node", str(script), "15000"],
                capture_output=True, text=True, timeout=300, env=env,  # family probes play for real (grid_puzzle: careful + fast swaps)
            )
            line = (r.stdout or "").strip().splitlines()[-1] if (r.stdout or "").strip() else ""
            # New play-agent exit codes:
            #   0 = PLAYABLE, 2 = NO-BOOT, 3 = FROZEN-BOOT (refuses to play),
            #   4 = scene up but no DECLARED gameplay scene, 5 = harness fail,
            #   6 = BLANK-RENDER (every layer passed but nothing is actually
            #   drawn — a direct pixel-content read, not a vision/LLM call;
            #   see verify-play.cjs's canvasEverNonUniform).
            rc = (r.returncode or 0)
            playable = rc == 0
            verdict["verdict"] = "playable" if playable else (
                "no-boot" if rc == 2 else
                "frozen" if rc == 3 else
                "scene-mismatch" if rc == 4 else
                "harness-error" if rc == 5 else
                "blank-render" if rc == 6 else
                "missing-assets" if rc == 7 else
                "game-error" if rc == 8 else
                "not-playable"
            )
            if scenes_path and os.path.isfile(scenes_path):
                try:
                    with open(scenes_path, encoding="utf-8") as _sf:
                        _sc = _json.load(_sf)
                    verdict["scene_keys"] = [s.get("key") for s in _sc.get("scenes", [])]
                    verdict["boot"] = _sc.get("boot")
                except Exception:
                    pass
            verdict["detail"] = r.stdout.strip()[-600:]
            # §6.4: the real headless-browser play transcript, threaded into L4 so
            # it judges live play evidence (L-A liveness / L-B agency / L-C progress)
            # rather than only the static source. Trimmed to bound prompt size.
            _full = (r.stdout or "").strip()
            verdict["transcript"] = _full[-4000:] if len(_full) > 4000 else _full
            verdict["exit"] = r.returncode
            verdict["console_errors"] = "NONE" if ("console errors: NONE" in (r.stdout or "")) else "present"
            # Self-repair (#7): lift the EXACT console errors (message text +
            # PAGEERROR stack) the verifier captured, so the persisted regen
            # evidence can embed them verbatim into the unit regen prompt.
            # One JSON array on its own line: "CONSOLE_ERRORS_JSON: [...]".
            try:
                for _ln in (r.stdout or "").splitlines():
                    if _ln.startswith("CONSOLE_ERRORS_JSON:"):
                        _errs = _json.loads(_ln[len("CONSOLE_ERRORS_JSON:"):].strip())
                        if isinstance(_errs, list) and _errs:
                            verdict["console_errors_detail"] = [
                                str(e)[:500] for e in _errs[:10]
                            ]
                        break
            except Exception:
                pass
            # Look at the game the way a player would (conductor/judging). Advisory unless
            # PROSPER_JUDGE_MODE=gate; a review that could not measure never fails a build.
            try:
                from conductor.judging import gate as _jg
                # scripts/repair_check.py calls this with a stub `self` that has no store
                _store = getattr(self, "store", None)
                _plan = _store.get_plan(pid) if _store else None
                _brief = f"{_plan.spec.title}. {_plan.spec.description}" if _plan else ""
                _rec = _jg.after_play(verdict, units_dir, _brief, family or "", pid)
                if _rec:
                    if _store:
                        _store.append_event(BuildEvent(project_id=pid, unit_id=None, kind="quality.review", payload=_rec))
                    print(f"[conductor] quality review for {pid} ({_rec.get('mode')}): "
                          f"works={_rec.get('works')} defects={len(_rec.get('defects') or [])} measured={_rec.get('measured')}")
            except Exception as _jq_e:
                print(f"[conductor] quality review skipped for {pid}: {_jq_e}")
            return verdict
        except Exception as e:
            verdict["verdict"] = "error"
            verdict["detail"] = str(e)[:300]
            return verdict
        finally:
            if proc:
                try:
                    proc.terminate()
                except Exception:
                    pass
            # Phase 3: tear down every backend uvicorn on EVERY exit path (incl.
            # timeout/exception). A leak here pins ports + orphan processes.
            for _bp in _backend_procs:
                try:
                    _bp.terminate()
                except Exception:
                    pass

    def get_status(self, project_id: str) -> Dict[str, Any]:
        """Get build status for a project."""
        plan = self.store.get_plan(project_id)
        if not plan:
            return {"error": "Project not found"}

        states = self.store.all_unit_states(project_id)
        units = []
        for unit in plan.units:
            state = states.get(unit.id, UnitState.PENDING)
            units.append({
                "id": unit.id,
                "title": unit.title,
                "kind": unit.kind.value,
                "status": state.value,
                "depends_on": unit.depends_on,
                "contracts_out": unit.contracts_out,
                "platform": unit.platform,
                "genre": unit.genre,
                "platform_layer": unit.platform_layer,
            })

        done = sum(1 for u in units if u["status"] == "approved")
        total = len(units)

        return {
            "project_id": project_id,
            "title": plan.spec.title,
            "platform": plan.spec.platform,
            "genre": plan.spec.genre,
            "units": units,
            "progress": {"done": done, "total": total, "pct": (done * 100 // total) if total else 0},
        }

    def get_unit_detail(self, project_id: str, unit_id: str) -> Dict[str, Any]:
        """Get detailed info for a specific unit."""
        plan = self.store.get_plan(project_id)
        if not plan:
            return {"error": "Project not found"}

        unit = next((u for u in plan.units if u.id == unit_id), None)
        if not unit:
            return {"error": "Unit not found"}

        state = self.store.get_unit_state(project_id, unit_id)
        events = self.store.get_unit_events(project_id, unit_id)

        return {
            "id": unit.id,
            "title": unit.title,
            "kind": unit.kind.value,
            "summary": unit.summary,
            "deliverables": unit.deliverables,
            "depends_on": unit.depends_on,
            "contracts_in": unit.contracts_in,
            "contracts_out": unit.contracts_out,
            "platform": unit.platform,
            "genre": unit.genre,
            "platform_layer": unit.platform_layer,
            "patch_budget": unit.patch_budget,
            "priority": unit.priority,
            "status": state.value,
            "events": [{"project_id": e.project_id, "unit_id": e.unit_id, "kind": e.kind, "payload": e.payload} for e in events],
        }

    def approve_unit(self, project_id: str, unit_id: str) -> bool:
        """Manually approve a unit."""
        try:
            self.store.set_unit_state(project_id, unit_id, UnitState.APPROVED)
            return True
        except Exception:
            return False

    def reject_unit(self, project_id: str, unit_id: str) -> bool:
        """Manually reject a unit."""
        try:
            self.store.set_unit_state(project_id, unit_id, UnitState.REJECTED)
            return True
        except Exception:
            return False

    def replay_unit(self, project_id: str, unit_id: str) -> bool:
        """Mark a unit as pending so it rebuilds."""
        try:
            self.store.set_unit_state(project_id, unit_id, UnitState.PENDING)
            return True
        except Exception:
            return False

    async def continue_build(self, project_id: str, options: Dict[str, Any]) -> bool:
        """Continue a stalled build by running the queue from current state."""
        try:
            plan = self.store.get_plan(project_id)
            if not plan:
                return False
            self._retire_stale_units(plan)

            # Check if all units are already approved
            states = self.store.all_unit_states(project_id)
            if all(s == UnitState.APPROVED for s in states.values()):
                print(f"[conductor] All units already approved for {project_id}, running post-merge verification")
                # Quality Layer 1.5 gate: an all-approved build can still be a
                # non-runnable folder if integration_pass never produced the
                # entry points (project.godot/main.gd/Main.tscn). Don't hand it
                # to post-merge as a happy build — re-arm the entry-point owner
                # and fall through to the queue so always-regen holds here too
                # (42f680ec merged 9/9 approved but shipped zero Godot entry
                # points). Invoke _run_build so the whole bounded loop applies.
                return await self._run_build(plan, options)

            # Resume through _run_build — the SAME gated path as a fresh start.
            # The old bespoke drive() here skipped the project completeness gate,
            # which is where godot_wirer.assemble_godot + the headless parse
            # probe live. A stalled-then-continued Godot build therefore shipped
            # whatever integration_pass left behind (an empty Main.tscn) with no
            # wiring, promotion, or parse evidence. _run_build drives the queue
            # from PENDING/READY units anyway, promotes entry points, runs the
            # bounded always-regen loop, and gates post-merge verification.
            # ALSO: re-arm units stranded in BUILDING by a crashed/killed server.
            # The queue only drives PENDING/READY units, and its stale-reset has
            # a 30-minute floor — a continue issued sooner than that would find
            # nothing to do and return success with half the DAG unbuilt.
            try:
                _rearmed = []
                for _uid, _st in states.items():
                    if _st == UnitState.BUILDING:
                        self.store.set_unit_state(project_id, _uid, UnitState.PENDING)
                        _rearmed.append(_uid)
                if _rearmed:
                    print(f"[conductor] Re-armed {len(_rearmed)} unit(s) stranded "
                          f"in BUILDING: {', '.join(_rearmed)}")
            except Exception as _re_arm_e:
                print(f"[conductor] BUILDING re-arm skipped: {_re_arm_e}")
            print(f"[conductor] Resuming {project_id} through the full gated "
                  f"build path (completeness gate + wirer + post-merge).")
            return await self._run_build(plan, options)
        except Exception as e:
            print(f"[conductor] Continue build failed: {e}")
            return False

    def get_contract(self, project_id: str, contract_id: str) -> Optional[Dict[str, Any]]:
        """Get a contract from the registry."""
        registry = ContractRegistry(self.workspace / "projects" / project_id / "contracts")
        contract = registry.get(contract_id)
        if contract:
            return {
                "id": contract.id,
                "kind": contract.kind.value,
                "owner_unit": contract.owner_unit,
                "version": contract.version,
                "body": contract.body,
            }
        return None

    def list_contracts(self, project_id: str) -> List[Dict[str, Any]]:
        """List all contracts for a project."""
        registry = ContractRegistry(self.workspace / "projects" / project_id / "contracts")
        contracts = []
        for cid, contract in registry.contracts.items():
            contracts.append({
                "id": contract.id,
                "kind": contract.kind.value,
                "owner_unit": contract.owner_unit,
                "version": contract.version,
            })
        return contracts

    def download_zip(self, project_id: str) -> Optional[bytes]:
        """Generate and return ZIP bytes for a completed project.

        Archives the merged, playable unit tree:
            data/conductor/projects/<project_id>/units/
        which is where the builder + merger write the final index.html, main.js,
        and per-unit scenes. Falls back to the project subtree if those aren't flat.

        FAIL-CLOSED: if the build was refused (refuse-to-ship, MERGE_FAILED, or
        EMPTY_BUILD) the zip is NOT returned, even if files exist on disk. A
        non-empty build must have been playability-verified (post-merge verdict
        == "playable") before any zip leaves the service.
        """
        import io
        import zipfile

        root = self.workspace / "projects" / project_id / "units"
        archive_root = root if root.is_dir() else self.workspace / "projects" / project_id
        if not archive_root.is_dir():
            return None

        # 1. Refusal markers left by the refuse-to-ship path.
        if (root / ".merge_failed").is_file():
            return None
        if (root / ".refused_to_ship").is_file():
            return None
        manifest_path = root / "__MERGE_MANIFEST__.json"
        if manifest_path.is_file():
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                if manifest.get("outcome") in {"MERGE_FAILED", "REFUSED", "EMPTY_BUILD"}:
                    return None
            except Exception:
                return None

        # 1b. Project-level build.failed event (refuse-to-ship, gate exhaustion).
        # This is the v1.txt "fail-open at the delivery surface" fix: even if
        # files exist on disk, a build that ended in build.failed must not
        # produce a downloadable zip.
        # RECOVERY FIX (2026-09-04): judge the LATEST terminal event, not any
        # historical one. A build that failed the play gate once (e.g. a
        # harness outage) and then re-ran through /continue to a playable
        # post-merge PASS was still blocked forever by its own stale
        # build.failed row — fail-closed became fail-stuck. Ordering key is
        # rowid (the events table is append-only).
        try:
            import sqlite3
            state_db = self.workspace / "conductor" / "state.db"
            if state_db.is_file():
                con = sqlite3.connect(str(state_db))
                row = con.execute(
                    "SELECT kind FROM events WHERE project_id=? AND "
                    "kind IN ('build.failed','post_merge_verification') "
                    "ORDER BY rowid DESC LIMIT 1",
                    (project_id,),
                ).fetchone()
                con.close()
                if row is not None and row[0] == "build.failed":
                    return None
        except Exception:
            pass

        # 2. Post-merge verdict must be "playable" for non-empty builds.
        verdict_path = root / "post_merge_verdict.json"
        if verdict_path.is_file():
            try:
                v = json.loads(verdict_path.read_text(encoding="utf-8"))
                if v.get("verdict") != "playable":
                    return None
            except Exception:
                return None

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for path in sorted(archive_root.rglob("*")):
                if path.is_file():
                    zf.write(path, path.relative_to(archive_root))
        return buf.getvalue()


# Singleton instance
_conductor_service: Optional[ConductorService] = None


def get_conductor_service() -> ConductorService:
    global _conductor_service
    if _conductor_service is None:
        _conductor_service = ConductorService()
    return _conductor_service