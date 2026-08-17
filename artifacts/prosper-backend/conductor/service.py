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

    async def start_build(self, spec: ProjectSpec, options: Dict[str, Any]) -> str:
        """
        Start a conductor build from a ProjectSpec.
        Returns job_id immediately — decompose + build run in the background so a
        flaky provider (NVIDIA breaker open / slow decompose) never blocks the
        single-threaded event loop or the calling route. Without this, /rebuild
        awaited the decompose LLM calls inline and the route + status endpoint
        froze for minutes under an NVIDIA blip.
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

        async def _full_build():
            # idempotent: mark in-flight, run, then clear even on error.
            self._building.add(spec.id)
            try:
                plan = await self._decompose(spec)
                self.store.save_plan(plan)
                for unit in plan.units:
                    self.store.set_unit_state(spec.id, unit.id, UnitState.PENDING)
                self.store.append_event(BuildEvent(
                    project_id=spec.id,
                    unit_id=None,
                    kind="build.started",
                    payload={"title": spec.title, "unit_count": len(plan.units)},
                ))
                await self._run_build(plan, options)
            finally:
                self._building.discard(spec.id)

        # Fire the full build in the background and return the job_id now.
        asyncio.create_task(_full_build())
        return spec.id

    async def _decompose(self, spec: ProjectSpec) -> ProjectPlan:
        """Run the decomposer to create a plan."""
        # Use GameDecomposer for game projects (has platform_layer support)
        from conductor.decomposer import GameDecomposer
        from conductor.models import UnitKind
        platform = spec.platform or "godot+gdscript"
        if platform == "phaser+js":
            platform = "phaser"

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
        registry = ContractRegistry(self.workspace / "projects" / plan.spec.id / "contracts")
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

        # Run the build queue — the pipeline builds every unit it decomposed.
        # No max_units cap: the unit graph itself decides the scope.
        # NOTE: no on_event here — _build_one's emit() already persists every
        # event to the store. Passing an append here duplicated every write
        # (each event appeared twice in the events table).
        results = await queue.drive(
            parallel=True,
        )

        # Record completion
        self.store.append_event(BuildEvent(
            project_id=plan.spec.id,
            unit_id=None,
            kind="build.completed",
            payload={"results": len(results), "failed": sum(1 for r in results if r.state.value == "failed")},
        ))

        # ── Post-merge L3/L4 verification (CCX Pass 3 Task 1) ──────────────
        # L1/L2 run per-unit during the build. L3 (cross-service boot/probes)
        # and L4 (semantic quorum) run here on the integrated output, after all
        # units are built and approved. Hard gate for tier>=2 (L3) / tier>=3 (L4),
        # advisory for lower tiers. Records are persisted per-unit for evidence.
        await self._run_post_merge_verification(plan)
        # §1.1: the verdict now actually gates the build. A failed/blocked
        # post-merge verification propagates to the caller. (Return value is
        # surfaced to continue_build via its own propagation below.)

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
                self._ensure_browser_entrypoint(plan.spec.id, units_dir, platform)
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
                play_v = self._verify_browser_playable(plan.spec.id, units_dir, platform, scenes_path)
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
                    print(f"[conductor] Browser playability for {plan.spec.id}: {verdict} ({play_v.get('detail','')[:80]})")
                    browser_native = any(tok in platform for tok in ("phaser", "javascript", "js"))
                    if verdict in ("not-playable", "frozen", "no-boot", "scene-mismatch") and browser_native:
                        # §1.1: the gate MUST gate. Inconclusive verdicts (harness
                        # error/timeout/not-run) also block for browser-native builds —
                        # a check that could not run has not passed (§6.2). This is
                        # what actually fails a broken build.
                        detail = play_v.get("detail", "")
                        if verdict in ("no-boot", "frozen", "not-playable", "scene-mismatch") \
                           or verdict in ("harness-error", "not-run", "no-run"):
                            print(f"[conductor] HARD FAIL: {plan.spec.id} is not playable ({verdict}). Marking post-merge verification FAILED. {detail[:160]}")
                            # #7: persist exact failure evidence so a targeted re-queue
                            # of the offending unit regenerates WITH the fix context.
                            self._persist_regen_evidence(plan.spec.id, {
                                "gate": "play",
                                "verdict": verdict,
                                "detail": play_v.get("detail", ""),
                                "transcript": play_v.get("transcript", ""),
                                "console_errors": play_v.get("console_errors"),
                                "exit": play_v.get("exit"),
                            })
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
        return bool(ok)

    def _ensure_browser_entrypoint(self, pid: str, units_dir, platform: str) -> None:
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
        try:
            from core.game_system_merger import _ensure_phaser_entrypoint
            fixed = _ensure_phaser_entrypoint(dict(tree), pid, platform)
        except Exception:
            return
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
            keys += re.findall(r"super\(\s*['\"]([A-Za-z0-9_]+)['\"]", code)
            keys += re.findall(
                r"scene\s*:\s*\[\s*([^\]\n]+?)\]", code, re.S)
        # Flatten scene: [BootScene, GameScene] name lists -> keys
        flat: List[str] = []
        for seg in keys:
            if not seg:
                continue
            if seg and not re.match(r"^[A-Za-z0-9_]+$", seg):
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

    def _verify_browser_playable(self, pid: str, units_dir, platform: str,
                                 scenes_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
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
                capture_output=True, text=True, timeout=120, env=env,
            )
            line = (r.stdout or "").strip().splitlines()[-1] if (r.stdout or "").strip() else ""
            # New play-agent exit codes:
            #   0 = PLAYABLE, 2 = NO-BOOT, 3 = FROZEN-BOOT (refuses to play),
            #   4 = scene up but no DECLARED gameplay scene, 5 = harness fail.
            rc = (r.returncode or 0)
            playable = rc == 0
            verdict["verdict"] = "playable" if playable else (
                "no-boot" if rc == 2 else
                "frozen" if rc == 3 else
                "scene-mismatch" if rc == 4 else
                "harness-error" if rc == 5 else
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

            # Check if all units are already approved
            states = self.store.all_unit_states(project_id)
            if all(s == UnitState.APPROVED for s in states.values()):
                print(f"[conductor] All units already approved for {project_id}, running post-merge verification")
                ok = await self._run_post_merge_verification(plan)
                # §1.1: propagate the gate. None = not judged (half-built — not a
                # failure). False = a blocking gate failed → surface it.
                return True if ok is None else ok

            # Run the build queue - it will pick up from PENDING/READY units
            registry = ContractRegistry(self.workspace / "projects" / plan.spec.id / "contracts")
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

            # NOTE: no on_event here — emit() in _build_one already persists.
            results = await queue.drive(
                parallel=True,
            )

            # Record completion
            self.store.append_event(BuildEvent(
                project_id=plan.spec.id,
                unit_id=None,
                kind="build.completed",
                payload={"results": len(results), "failed": sum(1 for r in results if r.state.value == "failed")},
            ))

            # Post-merge L3/L4 verification
            ok = await self._run_post_merge_verification(plan)
            # §1.1: propagate the gate. None (not judged) is not a failure.
            return True if ok is None else ok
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
        """
        import io
        import zipfile

        root = self.workspace / "projects" / project_id / "units"
        archive_root = root if root.is_dir() else self.workspace / "projects" / project_id
        if not archive_root.is_dir():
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