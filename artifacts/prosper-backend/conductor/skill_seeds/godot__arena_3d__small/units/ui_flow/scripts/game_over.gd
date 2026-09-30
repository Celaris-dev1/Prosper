extends Control
# End screen shown when the player dies or the arena is cleared. Enter or the button restarts.

var _title: Label
var _detail: Label
var _again: Button


func _ready() -> void:
	var bg := ColorRect.new()
	bg.color = Color(0.02, 0.0, 0.05, 0.85)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(center)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 10)
	center.add_child(box)
	_title = Label.new()
	_title.add_theme_font_size_override("font_size", 50)
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(_title)
	_detail = Label.new()
	_detail.add_theme_font_size_override("font_size", 20)
	_detail.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(_detail)
	_again = Button.new()
	_again.text = "PLAY AGAIN"
	_again.custom_minimum_size = Vector2(200, 44)
	_again.pressed.connect(_restart)
	box.add_child(_again)
	Events.player_died.connect(func(s: int, w: int) -> void: _show("GAME OVER", Color(1.0, 0.3, 0.4), s, w))
	Events.arena_cleared.connect(func(s: int, w: int) -> void: _show("ARENA CLEARED", Color(0.3, 1.0, 0.7), s, w))
	hide()


func _show(title: String, color: Color, score: int, wave: int) -> void:
	_title.text = title
	_title.add_theme_color_override("font_color", color)
	_detail.text = "Score %d  -  reached wave %d" % [score, wave]
	show()
	_again.grab_focus()


func _unhandled_key_input(event: InputEvent) -> void:
	if visible and event is InputEventKey and event.pressed and (event.keycode == KEY_ENTER or event.keycode == KEY_SPACE):
		_restart()


func _restart() -> void:
	if not visible:
		return
	hide()
	Events.start_requested.emit()
