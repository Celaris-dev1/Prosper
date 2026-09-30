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
	row.alignment = BoxContainer.ALIGNMENT_CENTER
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
	_hp.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_hp.custom_minimum_size = Vector2(120, 14)
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0.04, 0.06, 0.16, 0.85)
	bg.set_corner_radius_all(7)
	bg.border_color = Color(0.15, 0.9, 1.0)
	bg.set_border_width_all(1)
	var fill := StyleBoxFlat.new()
	fill.bg_color = Color(0.15, 0.9, 1.0)
	fill.set_corner_radius_all(7)
	_hp.add_theme_stylebox_override("background", bg)
	_hp.add_theme_stylebox_override("fill", fill)
	row.add_child(_hp)
	_wave = _label("WAVE 0")
	row.add_child(_wave)
	Events.start_requested.connect(func() -> void: show())
	Events.score_changed.connect(func(s: int) -> void: _score.text = "SCORE %d" % s)
	Events.health_changed.connect(func(h: int) -> void:
		_hp.value = h
		(_hp.get_theme_stylebox("fill") as StyleBoxFlat).bg_color = Color(0.15, 0.9, 1.0).lerp(Color(1.0, 0.25, 0.3), 1.0 - float(h) / 100.0))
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
