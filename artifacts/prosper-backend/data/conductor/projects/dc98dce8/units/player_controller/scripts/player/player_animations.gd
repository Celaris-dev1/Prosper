extends AnimationPlayer

class_name PlayerAnimations

enum AnimationState {IDLE, RUN, JUMP, FALL, WALL_SLIDE}

var current_state: AnimationState = AnimationState.IDLE

func _ready() -> void:
	# Load animations from the resource if available
	if ResourceLoader.exists("res://assets/animations/player.anim"):
		var anim_resource = load("res://assets/animations/player.anim")
		if anim_resource:
			add_animation_library("default", anim_resource)

	# Define animations programmatically as fallback
	_setup_animations()

func _setup_animations() -> void:
	# Idle animation
	var idle_anim = Animation.new()
	idle_anim.loop_mode = Animation.LOOP_LINEAR
	idle_anim.length = 1.0
	var idle_track = AnimationTrack.new()
	idle_track.type = Animation.TYPE_VALUE
	idle_track.interpolation_type = Animation.INTERPOLATION_LINEAR
	idle_track.add_key(0.0, 0)
	idle_track.add_key(0.5, 1)
	idle_track.add_key(1.0, 0)
	idle_anim.add_track(idle_track)
	add_animation("idle", idle_anim)

	# Run animation
	var run_anim = Animation.new()
	run_anim.loop_mode = Animation.LOOP_LINEAR
	run_anim.length = 0.5
	var run_track = AnimationTrack.new()
	run_track.type = Animation.TYPE_VALUE
	run_track.interpolation_type = Animation.INTERPOLATION_LINEAR
	run_track.add_key(0.0, 0)
	run_track.add_key(0.25, 1)
	run_track.add_key(0.5, 0)
	run_anim.add_track(run_track)
	add_animation("run", run_anim)

	# Jump animation
	var jump_anim = Animation.new()
	jump_anim.length = 0.2
	var jump_track = AnimationTrack.new()
	jump_track.type = Animation.TYPE_VALUE
	jump_track.add_key(0.0, 0)
	jump_track.add_key(0.1, 1)
	jump_track.add_key(0.2, 0)
	jump_anim.add_track(jump_track)
	add_animation("jump", jump_anim)

	# Fall animation
	var fall_anim = Animation.new()
	fall_anim.loop_mode = Animation.LOOP_LINEAR
	fall_anim.length = 0.5
	var fall_track = AnimationTrack.new()
	fall_track.type = Animation.TYPE_VALUE
	fall_track.add_key(0.0, 0)
	fall_track.add_key(0.25, 1)
	fall_track.add_key(0.5, 0)
	fall_anim.add_track(fall_track)
	add_animation("fall", fall_anim)

	# Wall slide animation
	var wall_slide_anim = Animation.new()
	wall_slide_anim.loop_mode = Animation.LOOP_LINEAR
	wall_slide_anim.length = 0.3
	var wall_slide_track = AnimationTrack.new()
	wall_slide_track.type = Animation.TYPE_VALUE
	wall_slide_track.add_key(0.0, 0)
	wall_slide_track.add_key(0.15, 1)
	wall_slide_track.add_key(0.3, 0)
	wall_slide_anim.add_track(wall_slide_track)
	add_animation("wall_slide", wall_slide_anim)

func play_active_animation(velocity: Vector2, is_on_floor: bool, is_wall_sliding: bool) -> void:
	var new_state: AnimationState

	if is_wall_sliding:
		new_state = AnimationState.WALL_SLIDE
	elif not is_on_floor:
		if velocity.y < 0:
			new_state = AnimationState.JUMP
		else:
			new_state = AnimationState.FALL
	else:
		if velocity.x != 0:
			new_state = AnimationState.RUN
		else:
			new_state = AnimationState.IDLE

	if new_state != current_state:
		current_state = new_state
		play(_get_animation_name(new_state))

func _get_animation_name(state: AnimationState) -> String:
	match state:
		AnimationState.IDLE: return "idle"
		AnimationState.RUN: return "run"
		AnimationState.JUMP: return "jump"
		AnimationState.FALL: return "fall"
		AnimationState.WALL_SLIDE: return "wall_slide"
	return "idle"