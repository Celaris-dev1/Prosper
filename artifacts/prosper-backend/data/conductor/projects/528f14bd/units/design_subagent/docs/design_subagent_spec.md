# Design Subagent Specification
**Unit:** `design_subagent`
**Kind:** Service
**Scope:** Autonomous validation and planning for Godot Block Breaker game design.

## Purpose
The Design Subagent ensures coherence between:
- `FRONTEND_SCENE_PLAN` (scene hierarchy and dependencies)
- Backlog (feature priorities and constraints)
- Generated design documents (scenes, assets, systems)

It validates:
1. **Scene Keys**: All referenced scenes exist and are uniquely identified.
2. **Dependencies**: No circular dependencies between scenes.
3. **Priorities**: Backlog priorities align with scene criticality.
4. **Asset Lists**: All assets are accounted for and properly typed.

## Components
| File | Role |
|------|------|
| `scripts/design_validator.gd` | Core validation logic (scene keys, types, backlog alignment) |
| `scripts/scene_planner.gd` | Generates and updates scene hierarchy plans |
| `scripts/dependency_checker.gd` | Detects circular dependencies and missing links |
| `tests/design_validation.test.gd` | Unit tests for all validators |

## Edge Cases Handled
- **Missing Scenes**: Throws `DesignValidationError` with missing scene IDs.
- **Circular Dependencies**: Detects and reports cycles in scene dependency graph.
- **Inconsistent Priorities**: Flags mismatches between backlog and scene priority.
- **Duplicate Assets**: Ensures asset lists have no duplicates.

## Inputs/Outputs
### Inputs
- `FRONTEND_SCENE_PLAN` (JSON): Scene hierarchy, dependencies, and metadata.
- `backlog.json`: Feature list with priorities and dependencies.
- `assets.json`: Asset inventory with types and usage.

### Outputs
- Validation report (JSON) with errors/warnings.
- Updated `FRONTEND_SCENE_PLAN` (if corrections are auto-applied).
- Dependency graph visualization (optional, for debugging).

## Error Handling
- **`DesignValidationError`**: Base class for all validation failures.
- **`CircularDependencyError`**: Subclass for dependency cycles.
- **`MissingSceneError`**: Subclass for unresolved scene references.

## Example Workflow
1. Load `FRONTEND_SCENE_PLAN` and `backlog.json`.
2. Run `DesignValidator.validate()`.
3. If errors exist, run `DependencyChecker.resolve_cycles()` (if auto-fix enabled).
4. Generate updated plan via `ScenePlanner.update_plan()`.
5. Output validation report.

## Security
- No network calls; all operations are local to the Godot project.
- Input files are validated for JSON schema compliance before processing.
- No secrets or sensitive data are handled.