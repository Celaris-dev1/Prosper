extends Camera2D

var target = null
var smooth_speed = 0.3

func _ready():
    target = get_tree().get_nodes_in_group("player")[0]

func _physics_process(delta):
    if target:
        smooth_track(target, smooth_speed)