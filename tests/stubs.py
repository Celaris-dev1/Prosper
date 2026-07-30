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