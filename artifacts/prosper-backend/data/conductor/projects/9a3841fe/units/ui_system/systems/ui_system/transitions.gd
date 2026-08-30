extends Node

## Handles all scene transitions and animations for the UI system
## Provides smooth transitions between UI states

signal transition_complete

@export var transition_speed: float = 1.0
@export var fade_duration: float = 0.5

var is_transitioning: bool = false
var current_alpha: float = 0.0

func start_fade_in(node: CanvasItem) -> void:
	if is_transitioning:
		return
	is_transitioning = true
	current_alpha = 0.0
	node.modulate.a = current_alpha
	node.visible = true

	var timer = get_tree().create_timer(fade_duration)
	timer.timeout.connect(_on_fade_in_timeout.bind(node))
	timer.start()

func start_fade_out(node: CanvasItem) -> void:
	if is_transitioning:
		return
	is_transitioning = true
	current_alpha = 1.0

	var timer = get_tree().create_timer(fade_duration)
	timer.timeout.connect(_on_fade_out_timeout.bind(node))
	timer.start()

func _on_fade_in_timeout(node: CanvasItem) -> void:
	current_alpha += (1.0 / fade_duration) * get_process_delta_time()
	if current_alpha >= 1.0:
		current_alpha = 1.0
		node.modulate.a = current_alpha
		is_transitioning = false
		emit_signal("transition_complete")
	else:
		node.modulate.a = current_alpha
		# Continue the fade in the next frame
		var timer = get_tree().create_timer(get_process_delta_time())
		timer.timeout.connect(_on_fade_in_timeout.bind(node))
		timer.start()

func _on_fade_out_timeout(node: CanvasItem) -> void:
	current_alpha -= (1.0 / fade_duration) * get_process_delta_time()
	if current_alpha <= 0.0:
		current_alpha = 0.0
		node.modulate.a = current_alpha
		node.visible = false
		is_transitioning = false
		emit_signal("transition_complete")
	else:
		node.modulate.a = current_alpha
		# Continue the fade in the next frame
		var timer = get_tree().create_timer(get_process_delta_time())
		timer.timeout.connect(_on_fade_out_timeout.bind(node))
		timer.start()

func slide_in(node: CanvasItem, from_direction: Vector2) -> void:
	node.position = get_viewport_rect().size * from_direction
	node.visible = true
	var target_pos = get_viewport_rect().size / 2
	var start_pos = node.position
	var duration = 0.5
	var elapsed = 0.0

	var timer = get_tree().create_timer(duration)
	timer.timeout.connect(_on_slide_timeout.bind(node, start_pos, target_pos, duration, elapsed))
	timer.start()

func _on_slide_timeout(node: CanvasItem, start_pos: Vector2, target_pos: Vector2, duration: float, elapsed: float) -> void:
	elapsed += get_process_delta_time()
	var t = min(elapsed / duration, 1.0)
	node.position = start_pos.lerp(target_pos, t)

	if t < 1.0:
		var timer = get_tree().create_timer(get_process_delta_time())
		timer.timeout.connect(_on_slide_timeout.bind(node, start_pos, target_pos, duration, elapsed))
		timer.start()
	else:
		emit_signal("transition_complete")