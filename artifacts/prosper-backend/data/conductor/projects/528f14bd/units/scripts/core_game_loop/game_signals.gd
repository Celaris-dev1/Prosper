extends RefCounted

# Game state signals
signal state_changed(old_state: int, new_state: int)
signal lives_changed(lives: int)
signal score_changed(score: int)
signal level_changed(level: int)
signal game_over
signal level_complete
signal game_started
signal game_paused
signal game_resumed