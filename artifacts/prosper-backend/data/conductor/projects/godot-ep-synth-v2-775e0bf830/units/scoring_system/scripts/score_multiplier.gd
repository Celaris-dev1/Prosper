extends RefCounted

class_name ScoreMultiplier

const ScoreConstants := preload("res://scripts/score_constants.gd")

var current_combo: int = 0
var last_kill_time: float = 0.0
var current_multiplier: int = 1

func update_combo(time_since_last_kill: float) -> void:
    if time_since_last_kill > ScoreConstants.COMBO_THRESHOLD_SECONDS:
        reset_combo()
    else:
        current_combo += 1
        current_multiplier = min(current_combo, ScoreConstants.MAX_COMBO_MULTIPLIER)
        current_multiplier = ScoreConstants.COMBO_MULTIPLIERS[current_multiplier - 1] if current_multiplier - 1 < ScoreConstants.COMBO_MULTIPLIERS.size() else ScoreConstants.MAX_COMBO_MULTIPLIER

func reset_combo() -> void:
    current_combo = 0
    current_multiplier = 1

func get_current_multiplier() -> int:
    return current_multiplier

func record_kill() -> void:
    last_kill_time = Time.get_ticks_msec() / 1000.0