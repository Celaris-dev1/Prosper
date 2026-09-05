extends Node

# UIManager coordinates HUD, MainMenu, and GameOverScreen.

@onready var hud: Control = $HUD
@onready var main_menu: Control = $MainMenu
@onready var game_over: Control = $GameOverScreen

func _ready() -> void:
    # Connect menu signals
    if main_menu.has_signal("start_game"):
        main_menu.connect("start_game", Callable(self, "_on_start_game"))
    if game_over.has_signal("restart_game"):
        game_over.connect("restart_game", Callable(self, "_on_restart_game"))
    show_main_menu()

func show_hud() -> void:
    hud.visible = true
    main_menu.visible = false
    game_over.visible = false

func show_main_menu() -> void:
    hud.visible = false
    main_menu.visible = true
    game_over.visible = false

func show_game_over(final_score: int) -> void:
    hud.visible = false
    main_menu.visible = false
    game_over.visible = true
    if game_over.has_method("show_final_score"):
        game_over.call("show_final_score", final_score)

func _on_start_game() -> void:
    show_hud()
    # Additional gameplay start logic can be handled by the core gameplay unit.

func _on_restart_game() -> void:
    show_main_menu()
    # Additional gameplay reset logic can be handled by the core gameplay unit.