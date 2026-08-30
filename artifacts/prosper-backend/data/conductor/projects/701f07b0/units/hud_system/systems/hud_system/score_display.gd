extends Control

# ScoreDisplay.gd - Manages and displays the player's score
signal score_updated(new_score: int)

@export var prefix_text: String = "SCORE: "
@export var font_size: int = 16
@export var text_color: Color = Color.WHITE
@export var comma_separator: bool = true

private var current_score: int = 0
private var score_label: Label

func _ready() -> void:
	score_label = $ScoreLabel
	_update_display()

func add_score(points: int) -> void:
	current_score += points
	_update_display()
	score_updated.emit(current_score)

func set_score(new_score: int) -> void:
	current_score = new_score
	_update_display()
	score_updated.emit(current_score)

func reset_score() -> void:
	current_score = 0
	_update_display()
	score_updated.emit(current_score)

func _update_display() -> void:
	if score_label:
		var display_score: String = str(current_score)
		if comma_separator:
			display_score = _format_with_commas(current_score)
		score_label.text = prefix_text + display_score
		score_label.add_theme_color_override("font_color", text_color)
		score_label.add_theme_font_size_override("font_size", font_size)

private func _format_with_commas(number: int) -> String:
	var str_num: String = str(abs(number))
	var result: String = ""
	var count: int = 0

	for i in range(str_num.length() - 1, -1, -1):
		if count > 0 and count % 3 == 0:
			result = "," + result
		result = str_num[i] + result
		count += 1

	if number < 0:
		result = "-" + result
	return result