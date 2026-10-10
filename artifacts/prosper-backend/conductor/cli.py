"""Conductor CLI.

Subcommands:
  plan       Decompose a spec file into a DAG and persist it.
  status     Show project state and per-unit progress.
  build      Drive the queue: build the next ready unit(s) with gating.
  approve    Manually approve a unit (when reviewing offline).
  reject     Manually reject a unit.
  replay     Re-mark an approved unit as pending so it rebuilds.
  stitch     Walk through open contract change requests.
  integrate  Run cross-unit integration tests for a project.
  ping       Health-check the orchestrator.
"""
from __future__ import annotations
import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

import yaml

from .builder import UnitBuilder
from .decomposer import Decomposer
from .gate import Gate
from .integrator import Integrator
from .models import BuildEvent, ProjectSpec, UnitState
from .orchestrator_client import OrchestratorClient
from .queue import BuildQueue
from .registry import ContractRegistry
from .state import Store
from .stitcher import Stitcher


def _workspace() -> Path:
    """Where builds and the state database live: PROSPER_WORKSPACE, else /workspace when it exists (the dev and server layout),
    else a folder inside the install, so a customer machine with no /workspace (every Windows PC) still works."""
    env = os.environ.get("PROSPER_WORKSPACE")
    if env:
        return Path(env)
    if Path("/workspace").is_dir():
        return Path("/workspace")
    return Path(__file__).resolve().parents[1] / "data" / "conductor"


def _store() -> Store:
    return Store(_workspace() / "conductor" / "state.db")


def _registry(project_id: str) -> ContractRegistry:
    return ContractRegistry(_workspace() / "projects" / project_id / "contracts")


def _project_root(project_id: str) -> Path:
    p = _workspace() / "projects" / project_id
    p.mkdir(parents=True, exist_ok=True)
    return p


def _client() -> OrchestratorClient:
    return OrchestratorClient()


def _load_spec(path: Path) -> ProjectSpec:
    if path.suffix in (".yaml", ".yml"):
        raw = yaml.safe_load(path.read_text())
    else:
        raw = json.loads(path.read_text())
    return ProjectSpec(**raw)


def cmd_plan(args: argparse.Namespace) -> int:
    spec = _load_spec(Path(args.spec))
    client = _client()
    print(f"[plan] orchestrator: {client.base_url}")
    print(f"[plan] decomposing project {spec.id!r}...")
    decomposer = Decomposer(client)
    plan = asyncio.run(decomposer.plan(spec))
    store = _store()
    store.save_plan(plan)
    print(f"[plan] saved {len(plan.units)} units")
    for u in plan.topo_order():
        deps = f" <- {','.join(u.depends_on)}" if u.depends_on else ""
        print(f"  {u.id:30s}  {u.kind.value:11s}  {u.title}{deps}")
    if plan.rationale:
        print(f"\nRationale:\n  {plan.rationale}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    store = _store()
    if not args.project:
        for p in store.list_projects():
            print(f"{p.id:30s}  {p.title}")
        return 0
    plan = store.get_plan(args.project)
    if not plan:
        print(f"Unknown project: {args.project}", file=sys.stderr)
        return 2
    states = store.all_unit_states(args.project)
    print(f"Project: {plan.spec.title}  ({plan.spec.id})")
    print(f"Units:   {len(plan.units)}")
    for u in plan.topo_order():
        s = states.get(u.id, UnitState.PENDING)
        print(f"  [{s.value:>16s}]  {u.id:30s}  {u.title}")
    open_ccrs = store.open_change_requests(args.project)
    if open_ccrs:
        print(f"\nOpen contract change requests: {len(open_ccrs)}")
        for cid, ccr in open_ccrs:
            print(f"  #{cid}  {ccr.contract_id}  by {ccr.requested_by}: {ccr.reason}")
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    store = _store()
    plan = store.get_plan(args.project)
    if not plan:
        print(f"Unknown project: {args.project}", file=sys.stderr)
        return 2
    client = _client()
    queue = BuildQueue(
        plan=plan,
        store=store,
        registry=_registry(args.project),
        builder=UnitBuilder(client=client),
        gate=Gate(interactive=True),
        workspace_root=_workspace(),
    )

    def on_event(ev: BuildEvent):
        print(f"  · {ev.kind}  {ev.unit_id or ''}  {ev.payload}")

    results = asyncio.run(queue.drive(on_event=on_event))
    if not results:
        print("Nothing ready to build. Check `conductor status`, `conductor stitch`, or approve pending units.")
        return 0
    print(f"\nBuilt {len(results)} unit(s):")
    for r in results:
        print(f"  {r.unit_id:30s}  {r.state.value}")
    return 0


def cmd_approve(args: argparse.Namespace) -> int:
    _store().set_unit_state(args.project, args.unit, UnitState.APPROVED)
    print(f"approved {args.unit}")
    return 0


def cmd_reject(args: argparse.Namespace) -> int:
    _store().set_unit_state(args.project, args.unit, UnitState.REJECTED)
    print(f"rejected {args.unit}")
    return 0


def cmd_replay(args: argparse.Namespace) -> int:
    _store().set_unit_state(args.project, args.unit, UnitState.PENDING)
    print(f"replayed {args.unit} (state -> pending)")
    return 0


def cmd_stitch(args: argparse.Namespace) -> int:
    store = _store()
    plan = store.get_plan(args.project)
    if not plan:
        print(f"Unknown project: {args.project}", file=sys.stderr)
        return 2
    s = Stitcher(plan=plan, store=store, registry=_registry(args.project), interactive=True)
    n = s.process_open()
    print(f"stitched {n} change request(s)")
    return 0


def cmd_integrate(args: argparse.Namespace) -> int:
    integ = Integrator(project_root=_project_root(args.project))
    reports = integ.run()
    failed = 0
    for r in reports:
        print(r.summary())
        if not r.ok:
            failed += 1
            print("--- stdout ---"); print(r.stdout[-2000:])
            print("--- stderr ---"); print(r.stderr[-2000:])
    return 1 if failed else 0


def cmd_ping(args: argparse.Namespace) -> int:
    client = _client()
    try:
        h = client.health()
    except Exception as e:
        print(f"orchestrator unreachable at {client.base_url}: {e}")
        return 1
    print(f"orchestrator OK at {client.base_url}: {h}")
    try:
        s = client.status()
        print(f"status: cpu={s.get('cpu')}  ram={s.get('ram')}")
    except Exception as e:
        print(f"(status endpoint failed — secret probably wrong: {e})")
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="conductor", description="Prosper Conductor")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_plan = sub.add_parser("plan", help="Decompose a spec file into a DAG")
    p_plan.add_argument("spec", help="Path to spec.yaml or spec.json")
    p_plan.set_defaults(func=cmd_plan)

    p_status = sub.add_parser("status", help="Show project / unit state")
    p_status.add_argument("project", nargs="?", help="Project id (omit to list)")
    p_status.set_defaults(func=cmd_status)

    p_build = sub.add_parser("build", help="Drive the build queue (builds the whole unit graph)")
    p_build.add_argument("project")
    p_build.set_defaults(func=cmd_build)

    p_app = sub.add_parser("approve", help="Approve a unit manually")
    p_app.add_argument("project")
    p_app.add_argument("unit")
    p_app.set_defaults(func=cmd_approve)

    p_rej = sub.add_parser("reject", help="Reject a unit manually")
    p_rej.add_argument("project")
    p_rej.add_argument("unit")
    p_rej.set_defaults(func=cmd_reject)

    p_rep = sub.add_parser("replay", help="Mark a unit pending so it rebuilds")
    p_rep.add_argument("project")
    p_rep.add_argument("unit")
    p_rep.set_defaults(func=cmd_replay)

    p_st = sub.add_parser("stitch", help="Walk through open contract change requests")
    p_st.add_argument("project")
    p_st.set_defaults(func=cmd_stitch)

    p_in = sub.add_parser("integrate", help="Run cross-unit integration tests")
    p_in.add_argument("project")
    p_in.set_defaults(func=cmd_integrate)

    p_pi = sub.add_parser("ping", help="Health-check the orchestrator")
    p_pi.set_defaults(func=cmd_ping)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
