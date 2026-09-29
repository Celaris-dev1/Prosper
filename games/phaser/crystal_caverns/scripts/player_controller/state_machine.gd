extends RefCounted

const PlayerConstants = preload("res://scripts/player_controller/constants.gd")
const PlayerStateMachine = preload("res://scripts/player_controller/state_machine.gd")
var player: CharacterBody2D
var current_state: State
var states: Dictionary = {}

var coyote_timer: float = 0.0
var jump_buffer_timer: float = 0.0

func _init(player: CharacterBody2D) -> void:
	self.player = player
	states["idle"] = IdleState.new(self)
	states["run"] = RunState.new(self)
	states["jump"] = JumpState.new(self)
	states["fall"] = FallState.new(self)
	states["wall_slide"] = WallSlideState.new(self)
	change_state("idle")

func change_state(new_state_name: String) -> void:
	if current_state:
		current_state.exit()
	current_state = states[new_state_name]
	current_state.enter()

func physics_update(delta: float) -> void:
	# Update timers
	coyote_timer = max(coyote_timer - delta, 0.0)
	jump_buffer_timer = max(jump_buffer_timer - delta, 0.0)
	
	# Check for jump input
	if Input.is_action_just_pressed("jump"):
		jump_buffer_timer = PlayerConstants.JUMP_BUFFER_TIME
	
	# Check for death
	if player.global_position.y > PlayerConstants.DEATH_Y:
		player.die()
		return
	
	# Let current state handle physics
	if current_state:
		current_state.physics_update(delta)
	
	# Clamp velocity to prevent speed hacks
	player.velocity = player.velocity.limit_length(PlayerConstants.MAX_SPEED)
	
	# Move the player
	player.move_and_slide()
	
	# Update coyote timer if on floor
	if player.is_on_floor():
		coyote_timer = PlayerConstants.COYOTE_TIME

func _get_horizontal_input() -> float:
	return Input.get_axis("move_left", "move_right")

func _apply_gravity(delta: float) -> void:
	player.velocity.y = min(player.velocity.y + PlayerConstants.GRAVITY * delta, PlayerConstants.MAX_FALL_SPEED)

func _apply_horizontal_movement(delta: float, target_speed: float) -> void:
	var input_dir := _get_horizontal_input()
	if input_dir != 0.0:
		player.velocity.x = move_toward(player.velocity.x, input_dir * target_speed, PlayerConstants.ACCELERATION * delta)
	else:
		player.velocity.x = move_toward(player.velocity.x, 0.0, PlayerConstants.FRICTION * delta)

func _try_jump() -> void:
	if coyote_timer > 0.0 or player.is_on_floor():
		player.velocity.y = PlayerConstants.JUMP_VELOCITY
		coyote_timer = 0.0
		jump_buffer_timer = 0.0
		change_state("jump")

func _try_wall_jump() -> void:
	if player.is_on_wall() and not player.is_on_floor():
		var wall_normal := player.get_wall_normal()
		player.velocity = Vector2(wall_normal.x * PlayerConstants.WALL_JUMP_VELOCITY.x, PlayerConstants.WALL_JUMP_VELOCITY.y)
		change_state("jump")

# Base State class
class State:
	var fsm: PlayerStateMachine
	func _init(fsm: PlayerStateMachine) -> void:
		self.fsm = fsm
	func enter() -> void: pass
	func exit() -> void: pass
	func physics_update(delta: float) -> void: pass

class IdleState extends State:
	func enter() -> void:
		fsm.player.velocity.x = 0.0
	func physics_update(delta: float) -> void:
		fsm._apply_gravity(delta)
		fsm._apply_horizontal_movement(delta, PlayerConstants.MOVE_SPEED)
		if fsm._get_horizontal_input() != 0.0:
			fsm.change_state("run")
		if fsm.jump_buffer_timer > 0.0:
			fsm._try_jump()
		if not fsm.player.is_on_floor():
			fsm.change_state("fall")

class RunState extends State:
	func physics_update(delta: float) -> void:
		fsm._apply_gravity(delta)
		fsm._apply_horizontal_movement(delta, PlayerConstants.MOVE_SPEED)
		if fsm._get_horizontal_input() == 0.0:
			fsm.change_state("idle")
		if fsm.jump_buffer_timer > 0.0:
			fsm._try_jump()
		if not fsm.player.is_on_floor():
			fsm.change_state("fall")

class JumpState extends State:
	func enter() -> void:
		fsm.player.velocity.y = PlayerConstants.JUMP_VELOCITY
	func physics_update(delta: float) -> void:
		fsm._apply_gravity(delta)
		fsm._apply_horizontal_movement(delta, PlayerConstants.MOVE_SPEED)
		if fsm.player.velocity.y >= 0.0:
			fsm.change_state("fall")
		# Allow variable jump height by releasing jump early
		if Input.is_action_just_released("jump") and fsm.player.velocity.y < 0.0:
			fsm.player.velocity.y *= 0.5

class FallState extends State:
	func physics_update(delta: float) -> void:
		fsm._apply_gravity(delta)
		fsm._apply_horizontal_movement(delta, PlayerConstants.MOVE_SPEED)
		if fsm.player.is_on_floor():
			fsm.change_state("idle")
		elif fsm.player.is_on_wall() and fsm.player.velocity.y > 0.0:
			fsm.change_state("wall_slide")
		if fsm.jump_buffer_timer > 0.0:
			fsm._try_jump()

class WallSlideState extends State:
	func enter() -> void:
		fsm.player.velocity.y = min(fsm.player.velocity.y, PlayerConstants.WALL_SLIDE_SPEED)
	func physics_update(delta: float) -> void:
		fsm._apply_gravity(delta)
		fsm.player.velocity.y = min(fsm.player.velocity.y, PlayerConstants.WALL_SLIDE_SPEED)
		fsm._apply_horizontal_movement(delta, PlayerConstants.MOVE_SPEED)
		if fsm.player.is_on_floor():
			fsm.change_state("idle")
		elif not fsm.player.is_on_wall():
			fsm.change_state("fall")
		if fsm.jump_buffer_timer > 0.0:
			fsm._try_wall_jump()