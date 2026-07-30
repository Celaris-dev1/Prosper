"""
Conductor Models — Contract B Compatible
========================================
These models are the wire format between every Conductor module.
Matches the shapes defined in Contract B (contract-b-stubs.md).
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional, List, Dict
from pydantic import BaseModel, Field


class UnitState(str, Enum):
    PENDING = "pending"
    READY = "ready"
    BUILDING = "building"
    AWAITING_REVIEW = "awaiting_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    BLOCKED = "blocked"
    FAILED = "failed"


class UnitKind(str, Enum):
    CONTRACTS = "contracts"
    SERVICE = "service"
    FRONTEND = "frontend"
    INTEGRATION = "integration"
    INFRA = "infra"
    TESTS = "tests"


class GameSystemUnit(BaseModel):
    """
    Game-specific unit subtype that carries game domain fields the generic Unit doesn't have.
    """
    id: str = Field(..., description="Stable slug, e.g. 'combat_system'")
    title: str
    kind: UnitKind
    summary: str
    deliverables: List[str] = Field(default_factory=list)
    depends_on: List[str] = Field(default_factory=list)
    contracts_in: List[str] = Field(default_factory=list)
    contracts_out: List[str] = Field(default_factory=list)
    estimated_endpoints: int = 0
    estimated_files: int = 0
    notes: str = ""

    # Game-specific fields — always present
    platform: str = Field(..., description="Target platform, e.g. 'godot+gdscript', 'roblox+lua', 'phaser+js'")
    genre: str = Field(..., description="Game genre, e.g. 'rpg', 'shooter', 'space_mmo', 'rts', 'open_world'")
    platform_layer: str = Field(default="shared", description="'backend' | 'client' | 'shared'")
    output_files: List[str] = Field(default_factory=list, description="Expected file paths this system produces")
    patch_budget: int = Field(default=12, description="Max patch rounds when verification fails")
    verify_after_build: bool = Field(default=True, description="Run GameVerifier after building this unit")
    priority: int = Field(default=99, description="Build priority (lower = earlier)")
    description: str = Field(default="", description="Detailed description of what to build")
    extra: Dict[str, Any] = Field(default_factory=dict, description="Extra arbitrary fields")
    external_dependencies: List[str] = Field(default_factory=list, description="External service dependencies")

    def to_unit(self) -> Unit:
        """Convert to generic Unit for compatibility with existing pipeline."""
        return Unit(
            id=self.id,
            title=self.title,
            kind=self.kind,
            summary=self.summary,
            deliverables=self.deliverables,
            depends_on=self.depends_on,
            contracts_in=self.contracts_in,
            contracts_out=self.contracts_out,
            estimated_endpoints=self.estimated_endpoints,
            estimated_files=self.estimated_files,
            notes=self.notes,
        )

    def to_dict(self) -> dict:
        """Serialize for SQLite storage."""
        return {
            "id": self.id,
            "title": self.title,
            "kind": self.kind.value if isinstance(self.kind, UnitKind) else self.kind,
            "summary": self.summary,
            "deliverables": self.deliverables,
            "depends_on": self.depends_on,
            "contracts_in": self.contracts_in,
            "contracts_out": self.contracts_out,
            "estimated_endpoints": self.estimated_endpoints,
            "estimated_files": self.estimated_files,
            "notes": self.notes,
            "platform": self.platform,
            "genre": self.genre,
            "platform_layer": self.platform_layer,
            "output_files": self.output_files,
            "patch_budget": self.patch_budget,
            "verify_after_build": self.verify_after_build,
            "priority": self.priority,
            "description": self.description,
            "extra": self.extra,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "GameSystemUnit":
        """Deserialize from SQLite storage."""
        kind = data.get("kind")
        if isinstance(kind, str):
            kind = UnitKind(kind)
        return cls(
            id=data["id"],
            title=data["title"],
            kind=kind,
            summary=data.get("summary", ""),
            deliverables=data.get("deliverables", []),
            depends_on=data.get("depends_on", []),
            contracts_in=data.get("contracts_in", []),
            contracts_out=data.get("contracts_out", []),
            estimated_endpoints=data.get("estimated_endpoints", 0),
            estimated_files=data.get("estimated_files", 0),
            notes=data.get("notes", ""),
            platform=data.get("platform", "godot+gdscript"),
            genre=data.get("genre", "shooter"),
            platform_layer=data.get("platform_layer", "shared"),
            output_files=data.get("output_files", []),
            patch_budget=data.get("patch_budget", 12),
            verify_after_build=data.get("verify_after_build", True),
            priority=data.get("priority", 99),
            description=data.get("description", ""),
            extra=data.get("extra", {}),
            external_dependencies=data.get("external_dependencies", []),
        )


class GameBuildJob(BaseModel):
    """
    Typed, SQLite-serializable job model replacing the scattered Dict[str, Any] job objects.
    """
    job_id: str
    title: str
    platform: str
    genre: str
    multiplayer: bool = False
    status: str = "pending"  # 'pending' | 'running' | 'done' | 'failed'
    created_at: float = Field(default_factory=lambda: __import__('time').time())
    updated_at: float = Field(default_factory=lambda: __import__('time').time())
    design_spec_json: Optional[str] = None
    balance_report_json: Optional[str] = None
    economy_report_json: Optional[str] = None
    current_unit_index: int = 0
    total_units: int = 0
    error: Optional[str] = None


class Unit(BaseModel):
    """Generic Unit (non-game) — Contract B shape"""
    id: str = Field(..., description="Stable slug, e.g. 'auth-service'")
    title: str
    kind: UnitKind
    summary: str
    deliverables: list[str] = Field(default_factory=list)
    depends_on: list[str] = Field(default_factory=list)
    contracts_in: list[str] = Field(default_factory=list, description="Contract IDs this unit consumes")
    contracts_out: list[str] = Field(default_factory=list, description="Contract IDs this unit produces")
    estimated_endpoints: int = 0
    estimated_files: int = 0
    notes: str = ""
    # Contract B fields
    domain: str = Field(default="generic", description="Domain this unit belongs to (e.g., 'combat', 'economy', 'assets')")
    platform: str = Field(default="generic", description="Target platform (e.g., 'roblox', 'godot', 'phaser', 'pygame', 'unity')")
    patch_budget_override: Optional[int] = Field(default=None, description="Override for patch budget from Contract E formula")
    # Game-specific fields (for compatibility with GameSystemUnit)
    platform_layer: str = Field(default="shared", description="'backend' | 'client' | 'shared'")
    output_files: List[str] = Field(default_factory=list, description="Expected file paths this system produces")
    patch_budget: int = Field(default=12, description="Max patch rounds when verification fails")
    verify_after_build: bool = Field(default=True, description="Run GameVerifier after building this unit")
    priority: int = Field(default=99, description="Build priority (lower = earlier)")
    description: str = Field(default="", description="Detailed description of what to build")
    extra: Dict[str, Any] = Field(default_factory=dict, description="Extra arbitrary fields")
    external_dependencies: List[str] = Field(default_factory=list, description="External service dependencies")


class ProjectSpec(BaseModel):
    id: str
    title: str
    one_liner: str
    description: str
    constraints: list[str] = Field(default_factory=list)
    target_stack: dict[str, str] = Field(default_factory=dict)


class ProjectPlan(BaseModel):
    spec: ProjectSpec
    units: list[Unit]
    rationale: str = ""

    def topo_order(self) -> list[Unit]:
        by_id = {u.id: u for u in self.units}
        seen: set[str] = set()
        out: list[Unit] = []

        def visit(u: Unit, stack: tuple[str, ...]) -> None:
            if u.id in seen:
                return
            if u.id in stack:
                cycle = " -> ".join(stack[stack.index(u.id):] + (u.id,))
                raise ValueError(f"Dependency cycle: {cycle}")
            for dep_id in u.depends_on:
                if dep_id not in by_id:
                    raise ValueError(f"Unit {u.id!r} depends on unknown unit {dep_id!r}")
                visit(by_id[dep_id], stack + (u.id,))
            seen.add(u.id)
            out.append(u)

        for u in self.units:
            visit(u, ())
        return out


class ContractKind(str, Enum):
    OPENAPI = "openapi"
    JSONSCHEMA = "jsonschema"
    SQL = "sql"
    TYPES = "types"


class Contract(BaseModel):
    id: str
    kind: ContractKind
    owner_unit: str
    version: int = 1
    body: str


class ContractChangeRequest(BaseModel):
    contract_id: str
    requested_by: str
    reason: str
    proposed_body: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class BuildEvent(BaseModel):
    project_id: str
    unit_id: Optional[str] = None
    kind: str
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class UnitBuildResult(BaseModel):
    unit_id: str
    state: UnitState
    files_changed: list[str] = Field(default_factory=list)
    test_summary: str = ""
    contract_change_requests: list[ContractChangeRequest] = Field(default_factory=list)
    notes: str = ""

    # Verifier and patch metadata stored in notes as key:value pairs:
    #   PATCH_ROUNDS:<n>             — patch rounds executed
    #   VERIFIED                     — verifier passed
    #   PATCH_BUDGET_EXHAUSTED       — budget exhausted without passing
    #   ESCALATE_TO_GATE             — escalated to human review
    #   DESIGN_REVISED               — DesignSubagent.revise() was called
    #   CONSISTENCY_WARNINGS:<n>     — cross-file consistency warning count
    #   SECURITY_FAILS:<comma,list>  — security checklist failures


# Service and UnitContract for integrator
class Service(BaseModel):
    """A microservice containing multiple systems"""
    id: str
    name: str
    systems: List[GameSystemUnit] = Field(default_factory=list)


class UnitContract(BaseModel):
    """Contract extracted from a built unit"""
    unit_id: str
    domain: str
    endpoints: List[Dict[str, Any]] = Field(default_factory=list)
    functions: List[Dict[str, Any]] = Field(default_factory=list)
    external_dependencies: List[str] = Field(default_factory=list)
    datastore_keys: List[str] = Field(default_factory=list)
    remote_events: List[str] = Field(default_factory=list)
    module_exports: List[str] = Field(default_factory=list)
    asset_manifest: Optional[Dict[str, Any]] = None


class ContractRegistry(BaseModel):
    """Registry of unit contracts"""
    contracts: Dict[str, UnitContract] = Field(default_factory=dict)

    def get(self, unit_id: str) -> Optional[UnitContract]:
        return self.contracts.get(unit_id)

    def write(self, unit_id: str, contract: UnitContract) -> None:
        self.contracts[unit_id] = contract

    def bundle_for_unit(self, unit: GameSystemUnit) -> Dict[str, UnitContract]:
        """Return contracts that this unit depends on"""
        result = {}
        for dep_id in unit.contracts_in:
            if dep_id in self.contracts:
                result[dep_id] = self.contracts[dep_id]
        return result