extends Node

# Game State Events
signal game_started
signal game_paused
signal game_unpaused
signal game_over
signal game_restarted
signal level_loaded(level_id: String)
signal level_completed(level_id: String)

# Player Events
signal player_died
signal player_respawned(spawn_position: Vector2)
signal player_health_changed(new_health: int)
signal player_score_changed(new_score: int)
signal player_gem_collected(gem_value: int)

# UI Events
signal show_game_over_screen
signal show_pause_menu
signal hide_pause_menu
signal show_level_complete_screen
signal show_main_menu
signal update_ui_health(health: int)
signal update_ui_score(score: int)
signal update_ui_high_scores(high_scores: Array) # Array of Dictionaries {name: String, score: int}

# System Events
signal new_high_score(score: int) # Emitted when a new score qualifies for the high score list
signal save_game_requested
signal load_game_requested