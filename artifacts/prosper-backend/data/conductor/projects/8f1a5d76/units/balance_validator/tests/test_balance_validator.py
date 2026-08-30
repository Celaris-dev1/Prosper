from unittest.mock import MagicMock
from balance_validator.services import BalanceValidatorService, CombatSimulationResult
from balance_validator.models import EnemyWave

def test_monte_carlo_simulation():
    service = BalanceValidatorService(simulation_runs=10)
    enemy_wave = EnemyWave(100, 1.5)
    player_stats = {'damage': 200}
    
    simulations = list(service.run_monte_carlo_simulation(enemy_wave, player_stats))
    assert len(simulations) == 10
    for sim in simulations:
        assert isinstance(sim, CombatSimulationResult)

def test_detect_dominant_strategy():
    service = BalanceValidatorService()
    simulations = [MagicMock(is_player_victory=True) for _ in range(6)] + [MagicMock(is_player_victory=False) for _ in range(4)]
    assert service.detect_dominant_strategy(simulations) is True