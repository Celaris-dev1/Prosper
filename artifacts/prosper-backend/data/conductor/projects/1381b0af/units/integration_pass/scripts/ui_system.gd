class_name UISystem
extends Node

var score_label
var lives_label
var message_label

func _ready():
	# Create labels programmatically
	score_label = Label.new()
	score_label.position = Vector2(10, 10)
	add_child(score_label)
	lives_label = Label.new()
	lives_label.position = Vector2(10, 40)
	add_child(lives_label)
	message_label = Label.new()
	message_label.position = Vector2(300, 300)
	add_child(message_label)

func update_score(new_score):
	score_label.text = "Score: " + str(new_score)

func update_lives(new_lives):
	lives_label.text = "Lives: " + str(new_lives)

func show_game_over():
	message_label.text = "Game Over"

func show_game_won():
	message_label.text = "You Win!"