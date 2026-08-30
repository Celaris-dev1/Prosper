extends RefCounted
class_name GameStates

# State management utilities
const GameConstants = preload("res://scripts/core_game_loop/game_constants.gd")
static func is_valid_transition(current_state: int, new_state: int) -> bool:
    match current_state:
        GameConstants.GameState.START:
            return new_state == GameConstants.GameState.PLAY or \
                   new_state == GameConstants.GameState.GAME_OVER
        GameConstants.GameState.PLAY:
            return new_state == GameConstants.GameState.PAUSE or \
                   new_state == GameConstants.GameState.GAME_OVER or \
                   new_state == GameConstants.GameState.LEVEL_COMPLETE
        GameConstants.GameState.PAUSE:
            return new_state == GameConstants.GameState.PLAY or \
                   new_state == GameConstants.GameState.GAME_OVER
        GameConstants.GameState.GAME_OVER:
            return new_state == GameConstants.GameState.START
        GameConstants.GameState.LEVEL_COMPLETE:
            return new_state == GameConstants.GameState.PLAY or \
                   new_state == GameConstants.GameState.START
    return false

static func get_state_name(state: int) -> String:
    match state:
        GameConstants.GameState.START: return "START"
        GameConstants.GameState.PLAY: return "PLAY"
        GameConstants.GameState.PAUSE: return "PAUSE"
        GameConstants.GameState.GAME_OVER: return "GAME_OVER"
        GameConstants.GameState.LEVEL_COMPLETE: return "LEVEL_COMPLETE"
    return "UNKNOWN"