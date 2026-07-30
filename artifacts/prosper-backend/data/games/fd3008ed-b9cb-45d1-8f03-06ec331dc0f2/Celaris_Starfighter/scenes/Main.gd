extends Node3D
class_name MainScene

@export var player_scene: PackedScene
@export var enemy_scene: PackedScene

var player: CharacterBody3D
var hud: Control
var selection_overlay: CanvasLayer
var buttons: Array[Button]
var start_button: Button
var instructions_label: Label

var _selection_state: bool = false

func _ready() -> void:
	GameManager.ship_selected.connect(_on_ship_selected)
	GameManager.player_died.connect(_on_game_over)
	
	# Setup UI
	selection_overlay = $HUD/SelectionOverlay
	buttons = [$HUD/SelectionOverlay/VBoxContainer/Ship1, 
			   $HUD/SelectionOverlay/VBoxContainer/Ship2, 
			   $HUD/SelectionOverlay/VBoxContainer/Ship3, 
			   $HUD/SelectionOverlay/VBoxContainer/Ship4]
	start_button = $HUD/SelectionOverlay/VBoxContainer/StartBtn
	instructions_label = $HUD/SelectionOverlay/VBoxContainer/Instructions
	
	for btn in buttons:
		btn.pressed.connect(_on_ship_select_btn)
	start_button.pressed.connect(_start_game)
	
	# Initial setup
	_update_selection_ui()

func _input(event: InputEvent) -> void:
	if not _selection_state: return
	
	if event.is_action_pressed("select_ship_1"): _select_ship(0)
	elif event.is_action_pressed("select_ship_2"): _select_ship(1)
	elif event.is_action_pressed("select_ship_3"): _select_ship(2)
	elif event.is_action_pressed("select_ship_4"): _select_ship(3)
	elif event.is_action_pressed("ui_accept"):
		if start_button.disabled:
			_start_game()

func _select_ship(index: int) -> void:
	if index >= 0 and index < 4:
		var ship_enum = GameManager.ShipClass(index)
		GameManager.set_ship_class(ship_enum)
		_update_selection_ui()

func _update_selection_ui() -> void:
	var ship_class = GameManager.selected_ship_class
	var names = ["Frigate", "Destroyer", "Cruiser", "Battleship"]
	
	for i in range(4):
		var btn = buttons[i]
		if i == ship_class:
			btn.modulate = Color(0.2, 0.6, 1.0) # Primary
			btn.text = "%d. %s (Selected)" % [i+1, names[i]]
		else:
			btn.modulate = Color(1, 1, 1)
			btn.text = "%d. %s" % [i+1, names[i]]

func _on_ship_select_btn() -> void:
	var idx = buttons.find(get_parent())
	if idx != -1:
		_select_ship(idx)

func _start_game() -> void:
	_selection_state = true
	selection_overlay.visible = false
	
	if player_scene:
		player = player_scene.instantiate()
		add_child(player)
		
		# Configure player based on selection
		var stats = ResourceManager.load_ship_stats(GameManager.selected_ship_class)
		if stats:
			player.configure_ship(stats)
			
		# Spawn initial wave
		GameManager.start_wave()

func _on_ship_selected(ship_class: GameManager.ShipClass) -> void:
	pass # Handled in UI update

func _on_game_over(score: int) -> void:
	SaveManager.save_high_score(score)
	get_tree().change_scene_to_file("res://scenes/Main.tscn")