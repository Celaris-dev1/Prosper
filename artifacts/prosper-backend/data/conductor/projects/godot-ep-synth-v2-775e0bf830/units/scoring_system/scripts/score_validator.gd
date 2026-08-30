extends RefCounted

class_name ScoreValidator

const ScoreConstants := preload("res://scripts/score_constants.gd")

func validate_score_increment(amount: int) -> bool:
    if amount <= 0:
        push_error("Invalid score increment: %d (must be positive)" % amount)
        return false
    if amount > ScoreConstants.SCORE_OVERFLOW_LIMIT:
        push_error("Score increment too large: %d (exceeds overflow limit)" % amount)
        return false
    return true

func validate_score_decrement(amount: int, current_score: int) -> bool:
    if amount <= 0:
        push_error("Invalid score decrement: %d (must be positive)" % amount)
        return false
    if current_score - amount < ScoreConstants.MIN_SCORE:
        push_error("Score decrement would result in negative score: %d - %d" % [current_score, amount])
        return false
    return true

func validate_combo_multiplier(multiplier: int) -> bool:
    if multiplier < 1 or multiplier > ScoreConstants.MAX_COMBO_MULTIPLIER:
        push_error("Invalid combo multiplier: %d (must be between 1 and %d)" % [multiplier, ScoreConstants.MAX_COMBO_MULTIPLIER])
        return false
    return true