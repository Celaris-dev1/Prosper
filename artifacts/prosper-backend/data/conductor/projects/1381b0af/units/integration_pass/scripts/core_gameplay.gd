class_name CoreGameplay
extends Node

# Ball properties
var ball_position = Vector2(400, 300)
var ball_velocity = Vector2(200, -200)
var ball_radius = 10

# Paddle properties
var paddle_position = Vector2(400, 550)
var paddle_width = 100
var paddle_height = 20

# Bricks
var bricks = []
var brick_rows = 5
var brick_cols = 8
var brick_width = 60
var brick_height = 20
var brick_spacing = 5

# Game state
var game_active = false
var game_manager

func _ready():
	_setup_bricks()

func _setup_bricks():
	for row in range(brick_rows):
		for col in range(brick_cols):
			var brick = {
				"position": Vector2(100 + col * (brick_width + brick_spacing), 50 + row * (brick_height + brick_spacing)),
				"size": Vector2(brick_width, brick_height),
				"alive": true
			}
			bricks.append(brick)

func _process(delta):
	if not game_active:
		return
	_move_paddle(delta)
	_move_ball(delta)
	_check_collisions()
	_check_win_lose()

func _move_paddle(delta):
	var direction = Input.get_axis("ui_left", "ui_right")
	paddle_position.x += direction * 300 * delta
	paddle_position.x = clamp(paddle_position.x, 50, 750)

func _move_ball(delta):
	ball_position += ball_velocity * delta
	# Bounce off walls
	if ball_position.x <= ball_radius or ball_position.x >= 800 - ball_radius:
		ball_velocity.x = -ball_velocity.x
	if ball_position.y <= ball_radius:
		ball_velocity.y = -ball_velocity.y
	# Bottom: lose life
	if ball_position.y > 600:
		game_manager.lose_life()
		if game_manager.lives > 0:
			_reset_ball()

func _check_collisions():
	# Paddle collision
	if ball_position.y + ball_radius >= paddle_position.y - paddle_height/2 and \
	   ball_position.y - ball_radius <= paddle_position.y + paddle_height/2 and \
	   ball_position.x >= paddle_position.x - paddle_width/2 and \
	   ball_position.x <= paddle_position.x + paddle_width/2:
		ball_velocity.y = -abs(ball_velocity.y)
		# Adjust x based on hit position
		var offset = (ball_position.x - paddle_position.x) / (paddle_width/2)
		ball_velocity.x = offset * 200

	# Brick collision
	for brick in bricks:
		if not brick.alive:
			continue
		if _rect_collision(ball_position, ball_radius, brick.position, brick.size):
			brick.alive = false
			game_manager.add_score(10)
			# Simple bounce: invert y
			ball_velocity.y = -ball_velocity.y
			break

func _rect_collision(circle_pos, circle_radius, rect_pos, rect_size):
	var closest_x = clamp(circle_pos.x, rect_pos.x, rect_pos.x + rect_size.x)
	var closest_y = clamp(circle_pos.y, rect_pos.y, rect_pos.y + rect_size.y)
	var dx = circle_pos.x - closest_x
	var dy = circle_pos.y - closest_y
	return (dx*dx + dy*dy) <= circle_radius*circle_radius

func _reset_ball():
	ball_position = Vector2(400, 300)
	ball_velocity = Vector2(200, -200)

func _check_win_lose():
	var all_dead = true
	for brick in bricks:
		if brick.alive:
			all_dead = false
			break
	if all_dead:
		game_manager.win_game()