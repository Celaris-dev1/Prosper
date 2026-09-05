extends CharacterBody3D

const Obstacle = preload("res://scripts/core_gameplay/obstacle.gd")
const Orb = preload("res://scripts/core_gameplay/orb.gd")
signal score_changed(new_score: int)
signal player_died

@export var forward_speed: float = 20.0
@export var lateral_speed: float = 10.0
@export var max_lateral_speed: float = 15.0

var score: int = 0
var alive: bool = true

@onready var hitbox: Area3D = $Hitbox

func _ready():
    # Ensure hitbox exists; if not, create it
    if not hitbox:
        hitbox = Area3D.new()
        hitbox.name = "Hitbox"
        add_child(hitbox)
        # Add a CollisionShape3D for the hitbox
        var shape = CollisionShape3D.new()
        var sphere = SphereShape3D.new()
        sphere.radius = 1.0
        shape.shape = sphere
        hitbox.add_child(shape)
    hitbox.body_entered.connect(_on_body_entered)
    # Set collision layers: player = layer 1, hitbox monitors layers 2 and 3
    collision_layer = 1
    collision_mask = 0
    hitbox.collision_layer = 0
    hitbox.collision_mask = 2 | 4  # obstacles (2) and orbs (4)

func _physics_process(delta):
    if not alive:
        return
    var input_dir = Vector3.ZERO
    # Keyboard input
    input_dir.x = Input.get_axis("move_left", "move_right")
    input_dir.y = Input.get_axis("move_up", "move_down")
    # Joystick input
    var joypads = Input.get_connected_joypads()
    if joypads.size() > 0:
        var device = joypads[0]
        if Input.is_joy_known(device):
            input_dir.x += Input.get_joy_axis(device, JOY_AXIS_LEFT_X)
            input_dir.y += Input.get_joy_axis(device, JOY_AXIS_LEFT_Y)
    # Clamp input vector length to 1
    if input_dir.length() > 1.0:
        input_dir = input_dir.normalized()
    # Set velocity: forward is -Z, lateral is X/Y
    velocity = Vector3(input_dir.x * lateral_speed, input_dir.y * lateral_speed, -forward_speed)
    move_and_slide()

func _on_body_entered(body: Node3D):
    if body is Obstacle:
        die()
    elif body is Orb:
        add_score(body.score_value)
        body.queue_free()

func add_score(amount: int):
    score += amount
    score_changed.emit(score)

func die():
    if alive:
        alive = false
        player_died.emit()
        set_physics_process(false)
        hitbox.monitoring = false
        # Optionally hide or disable player
        visible = false