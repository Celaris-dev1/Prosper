extends Control
# Main menu: Play (button, Enter or Space) starts the arena.

var _play: Button


func _ready() -> void:
	var bg := ColorRect.new()
	bg.color = Color(0.01, 0.02, 0.07, 0.62)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(center)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 10)
	center.add_child(box)
	var title: Label = _label("I O N   A R E N A", 58, Color(0.3, 0.93, 1.0))
	title.add_theme_color_override("font_outline_color", Color(0.1, 0.4, 0.9))
	title.add_theme_constant_override("outline_size", 10)
	box.add_child(title)
	box.add_child(_label("Survive the drone waves", 18, Color(0.85, 0.9, 1.0)))
	box.add_child(_label("WASD move   E jump   Space / click fire   Q R turn camera", 14, Color(0.6, 0.7, 0.95)))
	_play = Button.new()
	_play.text = "PLAY"
	_play.custom_minimum_size = Vector2(200, 48)
	_play.add_theme_font_size_override("font_size", 20)
	_play.add_theme_color_override("font_color", Color(0.02, 0.04, 0.1))
	_play.add_theme_color_override("font_hover_color", Color(0.02, 0.04, 0.1))
	_play.add_theme_color_override("font_focus_color", Color(0.02, 0.04, 0.1))
	for state in ["normal", "hover", "focus", "pressed"]:
		var sb := StyleBoxFlat.new()
		sb.bg_color = Color(0.15, 0.9, 1.0) if state != "pressed" else Color(0.1, 0.6, 0.75)
		sb.set_corner_radius_all(8)
		sb.shadow_color = Color(0.15, 0.9, 1.0, 0.55)
		sb.shadow_size = 14
		_play.add_theme_stylebox_override(state, sb)
	_play.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_play.pressed.connect(_start)
	box.add_child(_play)
	_play.grab_focus()


func _label(text: String, size: int, color: Color) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	return l


func _unhandled_key_input(event: InputEvent) -> void:
	if visible and event is InputEventKey and event.pressed and (event.keycode == KEY_ENTER or event.keycode == KEY_SPACE):
		_start()


func _start() -> void:
	if not visible:
		return
	hide()
	Events.start_requested.emit()
