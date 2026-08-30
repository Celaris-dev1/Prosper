extends CharacterBody2D

class_name PlayerController

@export var speed: float = 300.0
@export var jump_velocity: float = -400.0
@export var gravity: float = 1000.0
@export var wall_slide_gravity: float = 200.0
@export var spike_cooldown: float = 0.5

@onready var animation_player: AnimationPlayer = $AnimationPlayer
@onready var sprite: Sprite2D = $Sprite2D
@onready var collision_shape: CollisionShape2D = $CollisionShape2D

var is_wall_sliding: bool = false
var last_spike_hit: float = -spike_cooldown
var facing_right: bool = true

func _physics_process(delta: float) -> void:
	if is_instance_valid(animation_player):
		animation_player.play("idle")

	# Apply gravity
	if not is_on_floor():
		if is_wall_sliding:
			velocity.y += wall_slide_gravity * delta
		else:
			velocity.y += gravity * delta

	# Handle jump
	if Input.is_action_just_pressed("jump") and (is_on_floor() or is_wall_sliding):
		velocity.y = jump_velocity
		is_wall_sliding = false
		if is_instance_valid(animation_player):
			animation_player.play("jump")

	# Handle wall slide
	if not is_on_floor() and is_on_wall() and velocity.y > 0:
		is_wall_sliding = true
		if Input.is_action_pressed("move_left") or Input.is_action_pressed("move_right"):
			velocity.y = min(velocity.y, 50.0)
		if is_instance_valid(animation_player):
			animation_player.play("wall_slide")

	# Get input direction
	var direction: float = Input.get_axis("move_left", "move_right")
	if direction:
		velocity.x = direction * speed
		if is_instance_valid(sprite):
			sprite.flip_h = direction < 0
			facing_right = direction > 0
		if is_on_floor() and is_instance_valid(animation_player):
			animation_player.play("run")
	else:
		velocity.x = move_toward(velocity.x, 0, speed)

	# Clamp horizontal velocity
	if is_on_wall() and not is_on_floor():
		velocity.x = move_toward(velocity.x, 0, speed * 0.5)

	move_and_slide()

func _on_spike_hitbox_body_entered(body: Node2D) -> void:
	if body.is_in_group("spikes") and Time.get_ticks_msec() / 1000.0 - last_spike_hit > spike_cooldown:
		last_spike_hit = Time.get_ticks_msec() / 1000.0
		take_damage(1)

func take_damage(amount: int) -> void:
	# Emit signal or handle damage logic here
	pass

func _ready() -> void:
	# Initialize facing direction
	if is_instance_valid(sprite):
		sprite.flip_h = false
		facing_right = true