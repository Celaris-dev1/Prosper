extends Node

const GAME_WORLD_SCENE = preload("res://scenes/game_world.tscn")
const UI_SCENE = preload("res://scenes/ui_layer.tscn")

var game_world: Node2D
var ui_layer: Control

func _ready():
	game_world = GAME_WORLD_SCENE.instantiate()
	ui_layer = UI_SCENE.instantiate()
	
	add_child(game_world)
	add_child(ui_layer)
	
	game_world.start_game()
	ui_layer.start_game()