import logging
from .models import IntegrationReport
from player_controller import PlayerController
from level_system import LevelSystem
from scoring_system import ScoringSystem
from design_subagent import DesignSubagent

class IntegrationPassService:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.player_controller = PlayerController()
        self.level_system = LevelSystem()
        self.scoring_system = ScoringSystem()
        self.design_subagent = DesignSubagent()

    def run_integration_check(self):
        try:
            # Simulate checks with dependencies
            self.player_controller.test_movement()
            self.level_system.validate_level_structure()
            self.scoring_system.test_scoring_logic()
            self.design_subagent.validate_design_consistency()
            
            report = IntegrationReport(success=True, message="All systems integrated successfully.")
            self.logger.info("Integration Pass Successful")
            return report
        except Exception as e:
            report = IntegrationReport(success=False, message=f"Integration Failed: {str(e)}")
            self.logger.error("Integration Pass Failed", exc_info=True)
            return report