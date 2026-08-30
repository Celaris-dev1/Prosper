from __future__ import annotations

import random
from typing import List, Optional

from .models import (
    CombatEvent,
    PlayerStats,
    RunResult,
    SimulationConfig,
    SimulationResult,
    Strategy,
    WaveConfig,
)


class MonteCarloSimulator:
    """Runs Monte Carlo combat simulations based on a SimulationConfig."""

    def __init__(self, config: SimulationConfig):
        self.config = config
        self.rng = random.Random(config.random_seed)

    def run(self) -> SimulationResult:
        """Execute all simulation runs and return aggregated results."""
        runs = [self._simulate_run(i) for i in range(self.config.num_runs)]
        return SimulationResult(config=self.config, runs=runs)

    def _simulate_run(self, run_id: int) -> RunResult:
        player = self._apply_strategy(self.config.player_stats, self.config.strategy)
        total_time = 0.0
        kills = 0
        player_damage_taken = 0.0
        waves_completed = 0
        events: List[CombatEvent] = []

        for wave_idx, wave in enumerate(self.config.waves):
            wave_start_time = total_time
            events.append(CombatEvent(time=total_time, event_type="wave_start", details={"wave": wave_idx}))

            enemies: List[dict] = []
            next_spawn_time = total_time
            wave_complete = False
            player_alive = True

            while not wave_complete and player_alive:
                dt = 0.1  # fixed time step

                # Spawn enemies
                if len(enemies) < wave.num_enemies and total_time >= next_spawn_time:
                    enemy = {
                        "health": wave.enemy_stats.health,
                        "y": 0.0,
                        "x": self.rng.uniform(0, 1),
                        "speed": wave.enemy_stats.speed,
                        "damage": wave.enemy_stats.damage,
                        "fire_rate": wave.enemy_stats.fire_rate,
                        "last_shot_time": total_time,
                        "spawn_time": total_time,
                    }
                    enemies.append(enemy)
                    events.append(CombatEvent(time=total_time, event_type="spawn", details={"enemy_id": len(enemies) - 1}))
                    next_spawn_time = total_time + wave.spawn_interval

                # Player shooting
                shots = int(player.fire_rate * dt)
                for _ in range(shots):
                    if not enemies:
                        break
                    # Target nearest enemy (lowest y)
                    target = min(enemies, key=lambda e: e["y"])
                    if self.rng.random() < player.accuracy:
                        target["health"] -= player.damage
                        events.append(CombatEvent(time=total_time, event_type="hit", details={"enemy_id": enemies.index(target), "damage": player.damage}))
                        if target["health"] <= 0:
                            kill_time = total_time
                            ttk = kill_time - target["spawn_time"]
                            enemies.remove(target)
                            kills += 1
                            events.append(CombatEvent(time=kill_time, event_type="kill", details={"enemy_id": enemies.index(target) if target in enemies else -1, "ttk": ttk}))

                # Enemy movement and shooting
                for enemy in enemies[:]:
                    enemy["y"] += enemy["speed"] * dt
                    # Enemy shoots at player
                    if total_time - enemy["last_shot_time"] >= 1.0 / enemy["fire_rate"]:
                        enemy["last_shot_time"] = total_time
                        player_damage_taken += enemy["damage"]
                        events.append(CombatEvent(time=total_time, event_type="player_hit", details={"damage": enemy["damage"]}))
                    # Enemy reaches bottom
                    if enemy["y"] >= 1.0:
                        player_damage_taken += enemy["damage"] * 0.5
                        enemies.remove(enemy)
                        events.append(CombatEvent(time=total_time, event_type="player_hit", details={"damage": enemy["damage"] * 0.5, "reason": "reached_bottom"}))

                total_time += dt

                # Check wave completion
                if len(enemies) == 0 and total_time >= next_spawn_time:
                    wave_complete = True

                # Check player death
                if player_damage_taken >= player.shield:
                    player_alive = False
                    events.append(CombatEvent(time=total_time, event_type="game_over", details={"reason": "shield depleted"}))

            waves_completed += 1
            events.append(CombatEvent(time=total_time, event_type="wave_end", details={"wave": wave_idx}))

            if not player_alive:
                break

        return RunResult(
            run_id=run_id,
            total_time=total_time,
            kills=kills,
            player_damage_taken=player_damage_taken,
            waves_completed=waves_completed,
            events=events,
            strategy=self.config.strategy,
        )

    def _apply_strategy(self, stats: PlayerStats, strategy: Strategy) -> PlayerStats:
        """Return a copy of player stats modified by the chosen strategy."""
        modified = PlayerStats(
            damage=stats.damage,
            fire_rate=stats.fire_rate,
            shield=stats.shield,
            speed=stats.speed,
            accuracy=stats.accuracy,
        )
        if strategy == Strategy.AGGRESSIVE:
            modified.damage *= 1.2
            modified.fire_rate *= 1.2
            modified.shield *= 0.8
        elif strategy == Strategy.DEFENSIVE:
            modified.damage *= 0.8
            modified.fire_rate *= 0.8
            modified.shield *= 1.5
        # Balanced: no change
        return modified