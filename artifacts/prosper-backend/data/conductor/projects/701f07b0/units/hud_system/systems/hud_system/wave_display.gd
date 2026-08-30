extends Control

# WaveDisplay.gd - Shows current wave and timer information
signal wave_updated(wave: int, time_left: float)

@export var wave_text: String = "WAVE: "
@export var timer_text: String = "TIME: "
@export var font_size: int = 16
@export var text_color: Color = Color.WHITE
@export var warning_color: Color = Color.RED
@export var warning_threshold: float = 10.0  # seconds

private var current_wave: int = 0
private var time_remaining: float = 0.0
private var wave_label: Label
private var timer_label: Label

func _ready() -> void:
	wave_label = $WaveLabel
	timer_label = $TimerLabel
	_update_display()

func set_wave(wave: int) -> void:
	current_wave = wave
	_update_display()
	wave_updated.emit(current_wave, time_remaining)

func set_time_remaining(seconds: float) -> void:
	time_remaining = max(seconds, 0.0)
	_update_display()
	wave_updated.emit(current_wave, time_remaining)

func _update_display() -> void:
	if wave_label:
		wave_label.text = wave_text + str(current_wave)
		wave_label.add_theme_color_override("font_color", text_color)
		wave_label.add_theme_font_size_override("font_size", font_size)

	if timer_label:
		var minutes: int = int(time_remaining) / 60
		var secs: int = int(time_remaining) % 60
		timer_label.text = timer_text + "%02d:%02d" % [minutes, secs]

		# Change color if time is running low
		if time_remaining <= warning_threshold:
			timer_label.add_theme_color_override("font_color", warning_color)
		else:
			timer_label.add_theme_color_override("font_color", text_color)
		timer_label.add_theme_font_size_override("font_size", font_size)