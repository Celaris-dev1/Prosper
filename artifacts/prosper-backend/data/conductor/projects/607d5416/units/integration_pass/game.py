"""
Main game orchestration class.
Wires together player controller, combat system, enemy AI, and design subagent.
"""
import logging
from typing import Dict, Any

# Import from other units (already built)
from player_controller import PlayerController
from combat_system import CombatSystem
from enemy_ai import EnemyAI
from design_subagent import DesignSubagent

logger = logging.getLogger(__name__)

class Game:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.design = DesignSubagent(config.get("design", {}))
        self.player = PlayerController(config.get("player", {}))
        self.combat = CombatSystem(config.get("combat", {}))
        self.enemy_ai = EnemyAI(config.get("enemy", {}))
        self.running = False

    def run(self) -> None:
        """Main game loop."""
        self.running = True
        logger.info("Game starting: %s", self.config["game"]["title"])
        try:
            while self.running:
                self._process_input()
                self._update()
                self._render()
                self._tick()
        except KeyboardInterrupt:
            logger.info("Game interrupted by user")
        finally:
            self._cleanup()

    def _process_input(self) -> None:
        # Delegate to player controller
        self.player.handle_input()

    def _update(self) -> None:
        # Update enemies, combat, etc.
        self.enemy_ai.update(self.player.position)
        self.combat.process_combat(self.player, self.enemy_ai.active_enemies)

    def _render(self) -> None:
        # Use design subagent to get rendering config
        palette = self.design.get_palette()
        # In a real game, we'd render here
        pass

    def _tick(self) -> None:
        # Advance game clock, handle events
        pass

    def _cleanup(self) -> None:
        logger.info("Shutting down game")