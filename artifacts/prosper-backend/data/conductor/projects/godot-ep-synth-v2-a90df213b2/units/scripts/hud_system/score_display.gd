extends Label

# Score Display - Handles score rendering and animations
# Part of the HUD system, can be used independently if needed

var _current_score: int = 0
var _target_score: int = 0
var _animation_speed: float = 500.0
var _font_fallback: Font = null

func _ready() -> void:
	# Apply fallback font if main font is missing
	if font == null:
		_font_fallback = load_theme_font("font", "Font")
		if _font_fallback != null:
			font = _font_fallback
		else:
			printerr("ScoreDisplay: No font available, using default")
			font = get_font("font")  # Godot default

	# Initialize with current score
	update_score(_current_score)

func update_score(new_score: int) -> void:
	_target_score = new_score
	# Animate score changes
	if _current_score != _target_score:
		set_process(true)

func _process(delta: float) -> void:
	if _current_score == _target_score:
		set_process(false)
		return

	var direction: int = 1 if _target_score > _current_score else -1
	_current_score += int(_animation_speed * delta * direction)
	_current_score = clamp(_current_score, min(_target_score, _current_score), max(_target_score, _current_score))

	text = str(_current_score)

func set_animation_speed(speed: float) -> void:
	_animation_speed = max(speed, 0.0)