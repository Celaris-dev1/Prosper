# Contract B — CC0 Merge Stubs for CC1–CC5

These are the literal import stubs that CC1–CC5 will depend on. They come directly from the CC0 merge implementation.

---

## 1. `GameSystemUnit` — `conductor/models.py`

```python
class GameSystemUnit(BaseModel):
    """
    Game-specific unit subtype that carries game domain fields the generic Unit doesn't have.
    This extends Unit conceptually but is a separate model to avoid breaking existing non-game builds.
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

    # Game-specific fields
    platform: str = Field(..., description="Target platform, e.g. 'godot+gdscript', 'roblox+lua', 'phaser+js'")
    genre: str = Field(..., description="Game genre, e.g. 'rpg', 'shooter', 'space_mmo'")
    platform_layer: str = Field(default="shared", description="'backend' | 'client' | 'shared'")
    output_files: List[str] = Field(default_factory=list, description="Expected file paths this system produces")
    patch_budget: int = Field(default=12, description="Max patch rounds when verification fails")
    verify_after_build: bool = Field(default=True, description="Run GameVerifier after building this unit")
    priority: int = Field(default=99, description="Build priority (lower = earlier)")
    description: str = Field(default="", description="Detailed description of what to build")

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
        )
```

---

## 2. `GameBuildJob` — `conductor/models.py`

```python
class GameBuildJob(BaseModel):
    """
    Typed, SQLite-serializable job model replacing the scattered Dict[str, Any] job objects
    used in all three existing game routes.
    """
    job_id: str
    title: str
    platform: str
    genre: str
    multiplayer: bool = False
    status: str = "pending"  # pending | running | done | failed
    created_at: float = Field(default_factory=lambda: __import__('time').time())
    updated_at: float = Field(default_factory=lambda: __import__('time').time())
    design_spec_json: Optional[str] = None
    balance_report_json: Optional[str] = None
    economy_report_json: Optional[str] = None
    current_unit_index: int = 0
    total_units: int = 0
    error: Optional[str] = None
```

---

## 3. `UnitBuildResult` — `conductor/models.py`

```python
class UnitBuildResult(BaseModel):
    unit_id: str
    state: UnitState
    files_changed: list[str] = Field(default_factory=list)
    test_summary: str = ""
    contract_change_requests: list[ContractChangeRequest] = Field(default_factory=list)
    notes: str = ""
    # CC0 additions — verifier and patch loop metadata (stored in `notes` as key:value pairs)
    #   PATCH_ROUNDS:<n>       — number of patch rounds executed
    #   VERIFIED               — verifier eventually passed
    #   PATCH_BUDGET_EXHAUSTED — patch budget exhausted without passing
    #   ESCALATE_TO_GATE       — escalated to human review
    #   DESIGN_REVISED         — DesignSubagent.revise() was called
    #   CONSISTENCY_WARNINGS:<n> — cross-file consistency warnings count
    #   SECURITY_FAILS:<comma,list> — security checklist failures
```

---

## 4. `register_asset_router` — `core/game_asset_pipeline.py`

```python
# ════════════════════════════════════════════════════════════════════════════════
# Asset Router Hook — registered by CC5 (conductor/asset_fetcher/__init__.py)
# ════════════════════════════════════════════════════════════════════════════════
# If no router is registered, pipeline falls through to generation as normal.
# CC0 writes this hook. CC5 calls register_asset_router() at import time.
# ════════════════════════════════════════════════════════════════════════════════

_asset_router: Optional[Callable[[str, List[str], str], Optional[AssetResult]]] = None


def register_asset_router(router_fn: Callable[[str, List[str], str], Optional[AssetResult]]) -> None:
    """
    Register the asset router function. Called by CC5 at import time.

    router_fn signature:
      (entity_id: str, keywords: list[str], asset_type: str) -> AssetResult | None
    Returns None → pipeline proceeds to generation.
    Returns AssetResult → use the sourced asset, skip generation API call.

    asset_type is "sprite" or "model" (other types not routed).
    """
    global _asset_router
    _asset_router = router_fn
```

---

*Generated after CC0 merge — all 19 tests pass (`pytest tests/test_cc0.py -v`).*