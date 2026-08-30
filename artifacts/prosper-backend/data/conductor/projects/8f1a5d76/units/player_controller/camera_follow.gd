class_name CameraFollow
extends Camera2D

## Camera that smoothly follows a target node.

@export var target_path: NodePath
@export var smoothing_speed: float = 5.0

var target: Node2D

func _ready() -> void:
    if target_path:
        target = get_node(target_path) as Node2D
    else:
        # If no target, try to find the player by group
        var players = get_tree().get_nodes_in_group("player")
        if players.size() > 0:
            target = players[0] as Node2D

func _process(delta: float) -> void:
    if target:
        global_position = global_position.lerp(target.global_position, smoothing_speed * delta)