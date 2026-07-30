extends CharacterBody3D

signal shoot_requested(target: Vector3)

@onready var humanoid = $Humanoid
@onready var camera = $PlayerCamera

var user_id: int = 0
var character: Node3D

func _ready():
	user_id = get_tree().root.get_node("GameManager").get_local_player_id()
	character = self

func _physics_process(delta):
	move_and_slide()

func shoot(target: Vector3):
	shoot_requested.emit(target)

func take_damage(amount: float):
	humanoid.take_damage(amount)