extends Node

# Prosper boot autoload (project.godot -> run/main_scene -> Main.tscn).
# Declared as an autoload singleton "Prosper" in project.godot
# (config/autoload/Prosper="*res://main.gd"). Provides a tiny app-facing
# API and lets every gameplay scene self-start without assuming a
# globally declared boot node.

var start_time_ms: int = 0

func _ready() -> void:
    start_time_ms = Time.get_ticks_msec()

func _process(_delta: float) -> void:
    pass  # see get_time()

func get_time() -> float:
    return (Time.get_ticks_msec() - start_time_ms) / 1000.0
