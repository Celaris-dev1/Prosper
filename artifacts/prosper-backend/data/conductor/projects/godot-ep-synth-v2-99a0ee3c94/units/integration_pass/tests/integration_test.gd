extends "res://tests/test_base.gd"

func test_scene_flow():
	var scene = load("res://scenes/main_menu.tscn")
	assert(scene != null, "Scene should load successfully")
	yield scene.instantiate(), "completed"