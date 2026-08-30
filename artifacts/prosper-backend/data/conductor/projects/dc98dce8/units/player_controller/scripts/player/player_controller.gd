extends CharacterBody2D

class_name PlayerController

@export var speed: float = 300.0
@export var jump_velocity: float = -400.0
@export var gravity: float = 900.0
@export var spike_cooldown: float = 0.5
@export var wall_slide_speed: float = 100.0

var is_wall_sliding: bool = false
var last_spike_hit: float = -spike_cooldown
var can_jump: bool = true

@onready var animation_player: AnimationPlayer = $AnimationPlayer

func _physics_process(delta: float) -> void:
	# Handle gravity
	if not is_on_floor():
		velocity.y += gravity * delta

	# Handle wall sliding
	if is_on_wall() and not is_on_floor() and velocity.y > 0:
		is_wall_sliding = true
		velocity.y = min(velocity.y, wall_slide_speed)
	else:
		is_wall_sliding = false

	# Handle jump
	if Input.is_action_just_pressed("jump") and can_jump:
		if is_on_floor():
			velocity.y = jump_velocity
		elif is_wall_sliding:
			velocity.y = jump_velocity
			velocity.x = -sign(velocity.x) * speed * 0.75
		can_jump = false

	# Handle horizontal movement
	var direction: float = Input.get_axis("move_left", "move_right")
	if direction:
		velocity.x = direction * speed
		# Flip sprite based on direction
		$Sprite2D.flip_h = direction < 0
	else:
		velocity.x = move_toward(velocity.x, 0, speed)

	# Prevent mid-air jump until landing
	if is_on_floor():
		can_jump = true

	move_and_slide()

	# Update animation state
	animation_player.play_active_animation(velocity, is_on_floor(), is_wall_sliding)

func _ready() -> void:
	animation_player.connect("animation_finished", _on_animation_finished)

func _on_animation_finished(anim_name: String) -> void:
	pass

func take_damage() -> void:
	if Time.get_ticks_msec() / 1000.0 - last_spike_hit >= spike_cooldown:
		last_spike_hit = Time.get_ticks_msec() / 1000.0
		return true
	return false

func _on_body_entered(body: Node2D) -> void:
	if body.is_in_group("spikes") and take_damage():
		# Emit signal or handle damage (to be connected by game manager)
		pass