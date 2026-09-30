extends Control
# In-game HUD: score, wave and a health bar. Hidden until the arena starts.

var _score: Label
var _wave: Label
var _hp: ProgressBar


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var row := HBoxContainer.new()
	row.set_anchors_preset(Control.PRESET_TOP_WIDE)
	row.offset_left = 14
	row.offset_right = -14
	row.offset_top = 10
	row.add_theme_constant_override("separation", 24)
	add_child(row)
	_score = _label("SCORE 0")
	row.add_child(_score)
	_hp = ProgressBar.new()
	_hp.min_value = 0
	_hp.max_value = 100
	_hp.value = 100
	_hp.show_percentage = false
	_hp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_hp.custom_minimum_size = Vector2(120, 14)
	row.add_child(_hp)
	_wave = _label("WAVE 0")
	row.add_child(_wave)
	Events.start_requested.connect(func() -> void: show())
	Events.score_changed.connect(func(s: int) -> void: _score.text = "SCORE %d" % s)
	Events.health_changed.connect(func(h: int) -> void: _hp.value = h)
	Events.wave_changed.connect(func(w: int) -> void: _wave.text = "WAVE %d" % w)
	Events.player_died.connect(func(_s: int, _w: int) -> void: hide())
	Events.arena_cleared.connect(func(_s: int, _w: int) -> void: hide())
	hide()


func _label(text: String) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", 20)
	l.add_theme_color_override("font_color", Color(0.85, 0.94, 1.0))
	return l
