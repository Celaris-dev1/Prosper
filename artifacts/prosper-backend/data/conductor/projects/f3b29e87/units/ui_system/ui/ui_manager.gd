extends Control

signal start_game

func _ready() -> void:
    # Connect the StartButton if it exists in the scene.
    var start_btn = $StartButton
    if start_btn:
        start_btn.connect("pressed", Callable(self, "_on_start_pressed"))

func _on_start_pressed() -> void:
    emit_signal("start_game")