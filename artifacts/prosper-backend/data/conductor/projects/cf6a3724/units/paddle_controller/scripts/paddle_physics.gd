extends RefCounted

class_name PaddlePhysics

const PaddleConfig := preload("res://scripts/paddle_config.gd")

var config: PaddleConfig
var velocity: Vector2 = Vector2.ZERO
var position: Vector2 = Vector2.ZERO

func _init() -> void:
	config = PaddleConfig.new()

func update_velocity(input_vector: Vector2, delta: float) -> void:
	velocity = input_vector * config.DEFAULT_SPEED

func apply_movement(delta: float) -> Vector2:
	position += velocity * delta
	return position

func clamp_position(new_position: Vector2, paddle_width: float) -> Vector2:
	var half_width: float = paddle_width / 2.0
	var clamped_x: float = clamp(new_position.x, half_width, config.screen_width - half_width)
	return Vector2(clamped_x, new_position.y)