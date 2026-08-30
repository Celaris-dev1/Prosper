extends Node

var current_scene: Node = null

func _ready():
    load_scene("res://scenes/main_menu.tscn")

func load_scene(scene_path: String):
    if current_scene:
        current_scene.queue_free()
    var new_scene = load(scene_path)
    if new_scene:
        current_scene = new_scene.instantiate()
        add_child(current_scene)