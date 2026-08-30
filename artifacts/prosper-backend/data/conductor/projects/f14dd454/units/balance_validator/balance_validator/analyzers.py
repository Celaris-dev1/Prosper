from __future__ import annotations

import statistics
from typing import Dict, List, Tuple

from .models import RunResult, SimulationResult, Strategy


def dominant_strategy_analysis(results: SimulationResult) -> Dict[str, float]:
    """
    Compare strategies across runs and return average score per strategy.
    Score is defined as kills per second (higher is better).
    """
    strategy_scores: Dict[str, List[float]] = {}
    for run in results.runs:
        score = run.kills / run.total_time if run.total_time > 0 else 0.0
        strategy_scores.setdefault(run.strategy.value, []).append(score)

    averages = {strat: statistics.mean(scores) for strat, scores in strategy_scores.items()}
    return averages


def ttk_outlier_detection(results: SimulationResult, threshold: float = 3.0) -> List[Tuple[int, float]]:
    """
    Detect TTK outliers across all kill events.
    Returns list of (run_id, ttk) where ttk exceeds threshold * standard deviation above mean.
    """
    ttks = []
    for run in results.runs:
        for event in run.events:
            if event.event_type == "kill" and "ttk" in event.details:
                ttks.append((run.run_id, event.details["ttk"]))

    if len(ttks) < 2:
        return []

    values = [ttk for _, ttk in ttks]
    mean = statistics.mean(values)
    stdev = statistics.stdev(values) if len(values) > 1 else 0.0
    if stdev == 0:
        return []

    outliers = [(run_id, ttk) for run_id, ttk in ttks if ttk > mean + threshold * stdev]
    return outliers


def progression_pacing_analysis(results: SimulationResult) -> Dict[str, float]:
    """
    Analyze time per wave across runs.
    Returns average, min, max, and standard deviation of wave completion times.
    """
    wave_times: Dict[int, List[float]] = {}
    for run in results.runs:
        wave_start = None
        for event in run.events:
            if event.event_type == "wave_start":
                wave_start = event.time
            elif event.event_type == "wave_end" and wave_start is not None:
                wave_idx = event.details["wave"]
                wave_times.setdefault(wave_idx, []).append(event.time - wave_start)
                wave_start = None

    pacing = {}
    for wave_idx, times in wave_times.items():
        pacing[f"wave_{wave_idx}"] = {
            "mean": statistics.mean(times),
            "min": min(times),
            "max": max(times),
            "stdev": statistics.stdev(times) if len(times) > 1 else 0.0,
        }
    return pacing