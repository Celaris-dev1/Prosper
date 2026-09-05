extends Node
# UIManager - manages UI screens and connects to game signals.
# This should be an autoload named "UIManager".

signal start_game_requested
signal restart_game_requested

var hud: Control
var main_menu: Control
var game_over: Control

func _ready() -> void:
    # Find the UI nodes in the scene tree.
    # Assuming the UI is under a CanvasLayer named "UI" in the main scene.
    var ui_layer = get_node_or_null("/root/Main/UI")
    if ui_layer:
        hud = ui_layer.get_node_or_null("HUD")
        main_menu = ui_layer.get_node_or_null("MainMenu")
        game_over = ui_layer.get_node_or_null("GameOver")
    else:
        push_error("UI layer not found")

    # Connect to game signals
    var game = get_node_or_null("/root/Game")
    if game:
        game.score_updated.connect(_on_score_updated)
        game.game_over.connect(_on_game_over)
        game.game_started.connect(_on_game_started)
    else:
        push_error("Game node not found")

    # Connect UI button signals
    if main_menu:
        main_menu.start_game_pressed.connect(_on_start_game_pressed)
    if game_over:
        game_over.restart_game_pressed.connect(_on_restart_game_pressed)

    # Initially show main menu
    show_main_menu()

func show_main_menu() -> void:
    if main_menu:
        main_menu.visible = true
    if game_over:
        game_over.visible = false
    if hud:
        hud.visible = false

func show_game() -> void:
    if main_menu:
        main_menu.visible = false
    if game_over:
        game_over.visible = false
    if hud:
        hud.visible = true

func show_game_over() -> void:
    if main_menu:
        main_menu.visible = false
    if game_over:
        game_over.visible = true
    if hud:
        hud.visible = false

func _on_score_updated(score: int) -> void:
    if hud:
        hud.update_score(score)

func _on_game_over(final_score: int) -> void:
    show_game_over()
    if game_over:
        game_over.set_final_score(final_score)

func _on_game_started() -> void:
    show_game()
    if hud:
        hud.reset_score()

func _on_start_game_pressed() -> void:
    start_game_requested.emit()

func _on_restart_game_pressed() -> void:
    restart_game_requested.emit()