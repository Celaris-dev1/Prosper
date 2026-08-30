extends Node

var patrol_points = []
var aggro_radius = 200
var attack_pattern = "basic"
var difficulty_scale = 1.0

func _ready():
    if patrol_points:
        patrol()

func patrol():
    # Simple patrol implementation, to be expanded
    var target_point = patrol_points[0]
    move_towards(target_point)

func move_towards(target):
    # Basic movement towards a target point
    var direction = (target - get_position()).normalized()
    set_position(get_position() + direction * 50 * difficulty_scale)

func aggro_check(player_position):
    if distance_to(player_position) < aggro_radius:
        engage_player()

func engage_player():
    # Switch to attack mode
    attack_pattern = "aggressive"
    # TO DO: Implement more complex attack patterns based on difficulty and pattern type

func distance_to(target):
    return (get_position() - target).length()