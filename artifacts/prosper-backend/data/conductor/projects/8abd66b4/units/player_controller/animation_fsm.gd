class_name AnimationFSM
extends Node

@onready var animation_player: AnimationPlayer = $AnimationPlayer

var current_state: String = "idle"

func set_state(new_state: String) -> void:
    if new_state != current_state:
        current_state = new_state
        animation_player.play(new_state)