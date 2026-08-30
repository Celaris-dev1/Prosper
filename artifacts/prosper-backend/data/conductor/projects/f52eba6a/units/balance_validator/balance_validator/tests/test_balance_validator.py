"""Tests for the balance validator package."""

import sys
from pathlib import Path

# Ensure package is importable when running tests directly
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest

from balance_validator import (
    Action,
    BalanceAnalyzer,
    CombatSimulator,
    SimulationConfig,
    SimulationResult,
)
from player_controller import PlayerController, Enemy


class MockPlayer(PlayerController):
    """Mock player for tests."""

    def __init__(self, health=100, attack=20, defense=5, speed=10):
        self.health = health
        self.attack = attack
        self.defense = defense
        self.speed = speed


class MockEnemy(Enemy):
    """Mock enemy for tests."""

    def __init__(self, health=50, attack=10, defense=2, speed=8):
        self.health = health
        self.attack = attack
        self.defense = defense
        self.speed = speed


def test_simulator_runs_and_returns_result():
    sim = CombatSimulator(
        player_factory=lambda: MockPlayer(),
        enemy_factory=lambda: MockEnemy(),
        seed=42,
    )
    result = sim.run(iterations=100)
    assert result.iterations == 100
    assert result.wins + result.losses == 100
    assert result.win_rate == result.wins / 100
    assert len(result.ttk_values) == result.wins


def test_simulator_deterministic_with_seed():
    sim1 = CombatSimulator(
        player_factory=lambda: MockPlayer(),
        enemy_factory=lambda: MockEnemy(),
        seed=123,
    )
    sim2 = CombatSimulator(
        player_factory=lambda: MockPlayer(),
        enemy_factory=lambda: MockEnemy(),
        seed=123,
    )
    result1 = sim1.run(iterations=50)
    result2 = sim2.run(iterations=50)
    assert result1.wins == result2.wins
    assert result1.ttk_values == result2.ttk_values


def test_simulator_invalid_iterations():
    sim = CombatSimulator(
        player_factory=lambda: MockPlayer(),
        enemy_factory=lambda: MockEnemy(),
    )
    with pytest.raises(ValueError):
        sim.run(iterations=0)


def test_analyzer_detects_dominant_strategy():
    # Create a result where SHOOT is used in 90% of wins
    result = SimulationResult(iterations=100)
    result.wins = 90
    result.losses = 10
    result.winning_actions = [Action.SHOOT] * 81 + [Action.SLAM] * 9
    result.ttk_values = [5] * 90

    analyzer = BalanceAnalyzer(dominance_threshold=0.8)
    report = analyzer.analyze(result)
    assert any("shoot" in s for s in report.dominant_strategies)


def test_analyzer_detects_ttk_outliers():
    result = SimulationResult(iterations=10)
    result.wins = 10
    result.ttk_values = [5, 6, 5, 7, 5, 5, 20, 5, 6, 5]
    analyzer = BalanceAnalyzer(ttk_outlier_factor=2.0)
    report = analyzer.analyze(result)
    assert 20 in report.ttk_outliers


def test_analyzer_detects_pacing_issue():
    result = SimulationResult(iterations=100)
    result.wins = 30
    result.losses = 70
    result.ttk_values = [5] * 30
    analyzer = BalanceAnalyzer()
    report = analyzer.analyze(result)
    assert any("win rate" in s for s in report.pacing_issues)


def test_analyzer_no_issues():
    result = SimulationResult(iterations=100)
    result.wins = 80
    result.losses = 20
    result.ttk_values = [5] * 80
    result.winning_actions = [Action.SHOOT] * 40 + [Action.SLAM] * 40
    analyzer = BalanceAnalyzer()
    report = analyzer.analyze(result)
    assert report.dominant_strategies == []
    assert report.ttk_outliers == []
    assert report.pacing_issues == []
    assert "No balance issues" in report.summary