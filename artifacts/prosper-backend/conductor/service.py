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
import time
import uuid
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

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

    def _spec_to_plan(self, spec: ProjectSpec) -> ProjectPlan:
        """Convert a ProjectSpec to a ProjectPlan using the decomposer."""
        decomposer = Decomposer(self.client)
        # We need to run this in a thread since decomposer.plan is sync but uses async client
        loop = asyncio.get_event_loop()
        plan = loop.run_in_executor(None, decomposer.plan, spec)
        return asyncio.run(plan)

    async def start_build(self, spec: ProjectSpec, options: Dict[str, Any]) -> str:
        """
        Start a conductor build from a ProjectSpec.
        Returns job_id.
        """
        # Create plan
        plan = await self._decompose(spec)

        # Save plan to store
        self.store.save_plan(plan)

        # Initialize unit states to PENDING
        for unit in plan.units:
            self.store.set_unit_state(spec.id, unit.id, UnitState.PENDING)

        # Create build job record
        job_id = spec.id  # Use spec.id as job_id
        self.store.record_event(BuildEvent(
            project_id=spec.id,
            unit_id=None,
            kind="build.started",
            payload={"title": spec.title, "unit_count": len(plan.units)},
        ))

        # Start build in background
        asyncio.create_task(self._run_build(plan, options))

        return spec.id

    async def _decompose(self, spec: ProjectSpec) -> ProjectPlan:
        """Run the decomposer to create a plan."""
        decomposer = Decomposer(self.client)
        return decomposer.plan(spec)

    async def _run_build(self, plan: ProjectPlan, options: Dict[str, Any]):
        """Run the build queue."""
        registry = ContractRegistry(self.workspace / "projects" / plan.spec.id / "contracts")
        builder = UnitBuilder(client=self.client)
        gate = Gate(auto_approve=options.get("auto_approve", False))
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

        # Run the build queue
        results = await queue.drive(
            max_units=options.get("max_units"),
            on_event=lambda ev: self.store.record_event(ev),
            parallel=True,
        )

        # Record completion
        self.store.record_event(BuildEvent(
            project_id=plan.spec.id,
            unit_id=None,
            kind="build.completed",
            payload={"results": len(results), "failed": sum(1 for r in results if r.state.value == "failed")},
        ))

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
            "events": events,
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
        """Generate and return ZIP bytes for a completed project."""
        # This would use the integrator/stitcher to merge all units
        # For now, return None - implement with integrator
        from conductor.integrator import Integrator
        integ = Integrator(_project_root(project_id))
        reports = integ.run()
        # Collect all files from unit directories
        # This is a simplified version - full implementation would merge properly
        return None


# Singleton instance
_conductor_service: Optional[ConductorService] = None


def get_conductor_service() -> ConductorService:
    global _conductor_service
    if _conductor_service is None:
        _conductor_service = ConductorService()
    return _conductor_service