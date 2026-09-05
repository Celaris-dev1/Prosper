class_name UIManager
extends Node

# This script should be added as an autoload named "UIManager" in project settings.
# It manages the UI screens: main menu, HUD, and game over.

const GameOver = preload("res://scripts/ui_system/game_over.gd")
const HUD = preload("res://scripts/ui_system/hud.gd")
const MainMenu = preload("res://scripts/scripts/menu.gd")
var hud: Control
var main_menu: Control
var game_over: Control

func _ready() -> void:
    # Create UI instances
    hud = HUD.new()
    main_menu = MainMenu.new()
    game_over = GameOver.new()
    
    # Add them to the scene tree
    add_child(hud)
    add_child(main_menu)
    add_child(game_over)
    
    # Connect signals from buttons
    main_menu.start_button.pressed.connect(_on_start_pressed)
    game_over.restart_button.pressed.connect(_on_restart_pressed)
    game_over.main_menu_button.pressed.connect(_on_main_menu_pressed)
    
    # Start with main menu
    show_main_menu()

func show_main_menu() -> void:
    hud.visible = false
    game_over.visible = false
    main_menu.visible = true

func show_hud() -> void:
    main_menu.visible = false
    game_over.visible = false
    hud.visible = true

func show_game_over(final_score: int) -> void:
    main_menu.visible = false
    hud.visible = false
    game_over.visible = true
    game_over.set_final_score(final_score)

func update_score(score: int) -> void:
    hud.set_score(score)

func update_lives(lives: int) -> void:
    hud.set_lives(lives)

func _on_start_pressed() -> void:
    # Notify gameplay to start (via signal or direct call)
    # For now, just show HUD
    show_hud()
    # Emit a signal that gameplay can connect to
    start_game.emit()

func _on_restart_pressed() -> void:
    # Restart game
    show_hud()
    restart_game.emit()

func _on_main_menu_pressed() -> void:
    show_main_menu()
    return_to_main_menu.emit()

# Signals that gameplay can connect to
signal start_game
signal restart_game
signal return_to_main_menu