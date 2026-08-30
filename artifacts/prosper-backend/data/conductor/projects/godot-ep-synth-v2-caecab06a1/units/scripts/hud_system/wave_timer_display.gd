extends Label

# Wave Timer Display - Shows current wave and time remaining

signal timer_updated(new_time: float, new_wave: int)

@export var time_remaining: float = 0.0:
    set(value):
        time_remaining = value
        update_display()
        emit_signal("timer_updated", time_remaining, current_wave)

@export var current_wave: int = 1:
    set(value):
        current_wave = value
        update_display()
        emit_signal("timer_updated", time_remaining, current_wave)

func _ready():
    if not get_theme_font("font", "Font"):
        push_error("Missing font for WaveTimerDisplay")
        return
    update_display()

func update_display():
    var minutes = int(time_remaining) / 60
    var seconds = int(time_remaining) % 60
    text = "WAVE: %d | TIME: %02d:%02d" % [current_wave, minutes, seconds]

func _process(_delta):
    pass