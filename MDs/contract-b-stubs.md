# Contract B — Official CC0 Stubs
### All CCs import these shapes exactly. Do not modify. Generated from CC0 after 19/19 tests pass.

---

## How to use this file

Every CC that references `GameSystemUnit`, `GameBuildJob`, `UnitBuildResult`, or `register_asset_router` must stub them using the exact definitions below. Do not guess field names. Do not invent fields. Code against these shapes and these shapes only.

When CC0's real implementation is in place, your stubs are replaced automatically at the Integration Pass.

---

## 1. `GameSystemUnit` — `conductor/models.py`

```python
class GameSystemUnit(BaseModel):
    id: str                          # stable slug, e.g. 'combat_system'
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
    platform: str                    # e.g. 'godot+gdscript', 'roblox+lua', 'phaser+js'
    genre: str                       # e.g. 'rpg', 'shooter', 'space_mmo', 'rts', 'open_world'
    platform_layer: str = "shared"   # 'backend' | 'client' | 'shared'
    output_files: List[str] = Field(default_factory=list)
    patch_budget: int = 12
    verify_after_build: bool = True
    priority: int = 99
    description: str = ""

    def to_unit(self) -> Unit: ...
    def to_dict(self) -> dict: ...

    @classmethod
    def from_dict(cls, data: dict) -> "GameSystemUnit": ...
```

**Key facts for CCs:**
- `platform_layer` drives multi-service splitting in CC4's `integrator.py` — set it correctly
- `patch_budget` defaults to 12 for game units; CC3's verifier respects this cap
- `verify_after_build=False` for contract/infra units — CC3's verifier must check this flag
- `genre` and `platform` are the primary signals CC3 uses to select L4 genre scripts

---

## 2. `GameBuildJob` — `conductor/models.py`

```python
class GameBuildJob(BaseModel):
    job_id: str
    title: str
    platform: str
    genre: str
    multiplayer: bool = False
    status: str = "pending"          # 'pending' | 'running' | 'done' | 'failed'
    created_at: float                # time.time()
    updated_at: float                # time.time()
    design_spec_json: Optional[str] = None
    balance_report_json: Optional[str] = None
    economy_report_json: Optional[str] = None
    current_unit_index: int = 0
    total_units: int = 0
    error: Optional[str] = None
```

**Key facts for CCs:**
- `design_spec_json` is the serialised `DesignSubagent` output — CC1's `spec_extractor` populates this
- `balance_report_json` and `economy_report_json` are populated after CC3's verifier runs balance/economy checks
- `status` transitions: `pending → running → done | failed`

---

## 3. `UnitBuildResult` — `conductor/models.py`

```python
class UnitBuildResult(BaseModel):
    unit_id: str
    state: UnitState
    files_changed: List[str] = Field(default_factory=list)
    test_summary: str = ""
    contract_change_requests: List[ContractChangeRequest] = Field(default_factory=list)
    notes: str = ""
    # Verifier and patch metadata stored in notes as key:value pairs:
    #   PATCH_ROUNDS:<n>             — patch rounds executed
    #   VERIFIED                     — verifier passed
    #   PATCH_BUDGET_EXHAUSTED       — budget exhausted without passing
    #   ESCALATE_TO_GATE             — escalated to human review
    #   DESIGN_REVISED               — DesignSubagent.revise() was called
    #   CONSISTENCY_WARNINGS:<n>     — cross-file consistency warning count
    #   SECURITY_FAILS:<comma,list>  — security checklist failures
```

**Key facts for CCs:**
- CC3's patch loop writes `PATCH_ROUNDS:<n>` into `notes` on every unit it processes
- CC3's L3 cross-service checker writes `CONSISTENCY_WARNINGS:<n>` into `notes`
- Gate is triggered when `state == UnitState.AWAITING_REVIEW` — CC3 must set this correctly when `PATCH_BUDGET_EXHAUSTED`
- Do not add new fields to `UnitBuildResult` — use the `notes` key:value convention instead

---

## 4. `register_asset_router` — `core/game_asset_pipeline.py`

```python
_asset_router: Optional[Callable[[str, List[str], str], Optional[AssetResult]]] = None

def register_asset_router(
    router_fn: Callable[[str, List[str], str], Optional[AssetResult]]
) -> None:
    """
    Register the asset router. Called by CC5 at import time.

    router_fn signature:
        entity_id: str      — stable entity slug, e.g. 'frigate', 'goblin_enemy'
        keywords: list[str] — search keywords derived from entity_id
        asset_type: str     — 'sprite' or 'model'

    Returns None  → pipeline falls through to generation API (normal path)
    Returns AssetResult → use sourced asset, skip generation API call entirely
    """
    global _asset_router
    _asset_router = router_fn
```

**Key facts for CCs:**
- CC5 calls `register_asset_router(route_asset)` in `conductor/asset_fetcher/__init__.py`
- CC4's `asset_decomposer.py` does NOT call this — it only produces the entity list
- CC4's `game_asset_pipeline.py` checks `_asset_router` inside `_gen_sprite()` and `_gen_3d_model()` before any API call
- `asset_type` is always `"sprite"` or `"model"` — CC5 must handle both
- Router failure (exception) is never fatal — always falls through to generation

---

## Stub file for testing

Every CC's test suite should import stubs from this shape. Copy-paste this into your `tests/conftest.py` or a `tests/stubs.py`:

```python
# tests/stubs.py — Contract B stubs for CC1–CC5 test suites
# Do not modify. Derived from CC0 implementation.

from unittest.mock import MagicMock

def make_game_system_unit(**overrides) -> MagicMock:
    unit = MagicMock()
    unit.id = overrides.get("id", "test_system")
    unit.title = overrides.get("title", "Test System")
    unit.platform = overrides.get("platform", "godot+gdscript")
    unit.genre = overrides.get("genre", "rpg")
    unit.platform_layer = overrides.get("platform_layer", "shared")
    unit.patch_budget = overrides.get("patch_budget", 12)
    unit.verify_after_build = overrides.get("verify_after_build", True)
    unit.depends_on = overrides.get("depends_on", [])
    unit.output_files = overrides.get("output_files", [])
    unit.description = overrides.get("description", "")
    unit.priority = overrides.get("priority", 99)
    return unit

def make_game_build_job(**overrides) -> MagicMock:
    job = MagicMock()
    job.job_id = overrides.get("job_id", "test-job-001")
    job.title = overrides.get("title", "Test Game")
    job.platform = overrides.get("platform", "godot+gdscript")
    job.genre = overrides.get("genre", "rpg")
    job.multiplayer = overrides.get("multiplayer", False)
    job.status = overrides.get("status", "pending")
    job.total_units = overrides.get("total_units", 0)
    job.current_unit_index = overrides.get("current_unit_index", 0)
    return job

def make_unit_build_result(**overrides) -> MagicMock:
    result = MagicMock()
    result.unit_id = overrides.get("unit_id", "test_system")
    result.state = overrides.get("state", "approved")
    result.files_changed = overrides.get("files_changed", [])
    result.notes = overrides.get("notes", "")
    result.test_summary = overrides.get("test_summary", "")
    result.contract_change_requests = overrides.get("contract_change_requests", [])
    return result
```

---

*Contract B — generated from CC0 after all 19 tests passed. July 29, 2026.*
