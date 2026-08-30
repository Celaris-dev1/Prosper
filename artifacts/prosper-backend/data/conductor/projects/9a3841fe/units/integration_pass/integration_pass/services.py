import json
import logging
from pathlib import Path
from typing import Dict, List, Optional

from .models import DependencyNode, WorkflowResult

logger = logging.getLogger(__name__)

class WorkflowValidator:
    """Validates cross-system workflows (e.g., player climbs -> collects gear -> reaches summit)."""

    def __init__(self, dependency_graph: Dict[str, DependencyNode]):
        self.graph = dependency_graph
        self._workflow_results: List[WorkflowResult] = []

    def validate_workflow(
        self,
        workflow_name: str,
        steps: List[Dict[str, str]],
        initial_state: Optional[Dict[str, Dict]] = None,
    ) -> WorkflowResult:
        """
        Execute a workflow and validate system transitions.

        Args:
            workflow_name: Unique identifier for the workflow.
            steps: List of steps, each with "system", "action", and "expected_signal".
            initial_state: Optional initial state for systems.

        Returns:
            WorkflowResult with pass/fail and details.
        """
        result = WorkflowResult(workflow_name=workflow_name)
        current_state = initial_state or {}

        for i, step in enumerate(steps):
            system_id = step["system"]
            action = step["action"]
            expected_signal = step.get("expected_signal")

            if system_id not in self.graph:
                result.errors.append(f"Step {i}: System '{system_id}' not in dependency graph")
                continue

            # Simulate action (in real use, this would call the actual system)
            try:
                # Placeholder for actual system interaction
                if action == "initialize":
                    self.graph[system_id].is_initialized = True
                elif action == "climb":
                    if not self.graph[system_id].is_initialized:
                        raise RuntimeError(f"System {system_id} not initialized")
                    # Simulate climbing logic
                    pass
                elif action == "collect_gear":
                    # Simulate gear collection
                    pass
                elif action == "reach_summit":
                    # Simulate summit check
                    pass

                # Validate expected signal (e.g., "game_over" from stamina depletion)
                if expected_signal:
                    # In real use, this would check system signals
                    pass

                # Update state
                if system_id not in current_state:
                    current_state[system_id] = {}
                current_state[system_id][action] = True

            except Exception as e:
                result.errors.append(f"Step {i}: {str(e)}")
                result.passed = False

        result.system_states = current_state
        if not result.errors:
            result.passed = True
        self._workflow_results.append(result)
        return result

    def get_results(self) -> List[WorkflowResult]:
        """Return all workflow results."""
        return self._workflow_results

class IntegrationTester:
    """Runs end-to-end integration tests."""

    def __init__(self, validator: WorkflowValidator):
        self.validator = validator

    def run_all_tests(self) -> List[WorkflowResult]:
        """Run all predefined integration tests."""
        results = []

        # Test 1: Player climbs and collects gear
        results.append(self.validator.validate_workflow(
            workflow_name="climb_and_collect",
            steps=[
                {"system": "player_controller", "action": "initialize"},
                {"system": "movement_system", "action": "climb", "expected_signal": "ledge_grabbed"},
                {"system": "scoring_system", "action": "collect_gear", "expected_signal": "score_updated"},
            ],
        ))

        # Test 2: Stamina depletion triggers game_over
        results.append(self.validator.validate_workflow(
            workflow_name="stamina_depletion",
            steps=[
                {"system": "player_controller", "action": "initialize"},
                {"system": "movement_system", "action": "climb"},
                {"system": "combat_system", "action": "take_damage", "expected_signal": "stamina_depleted"},
                {"system": "ui_system", "action": "show_game_over", "expected_signal": "game_over"},
            ],
        ))

        # Test 3: Reach summit
        results.append(self.validator.validate_workflow(
            workflow_name="reach_summit",
            steps=[
                {"system": "player_controller", "action": "initialize"},
                {"system": "movement_system", "action": "climb"},
                {"system": "level_system", "action": "reach_summit", "expected_signal": "level_complete"},
                {"system": "audio_system", "action": "play_victory", "expected_signal": "audio_played"},
            ],
        ))

        return results