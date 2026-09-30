extends Node2D
# Minimal working game used to prove the Godot play gate says "playable" when it should:
# a drawn scene, a square that follows the arrow keys / WASD / Space, and an animated circle.
var pos := Vector2(200, 400)
var t := 0.0

func _process(delta: float) -> void:
	t += delta
	var v := Vector2.ZERO
	if Input.is_key_pressed(KEY_RIGHT) or Input.is_key_pressed(KEY_D):
		v.x += 1
	if Input.is_key_pressed(KEY_LEFT) or Input.is_key_pressed(KEY_A):
		v.x -= 1
	if Input.is_key_pressed(KEY_UP) or Input.is_key_pressed(KEY_SPACE):
		v.y -= 1
	pos += v * 300.0 * delta
	pos.x = clampf(pos.x, 20.0, 1260.0)
	pos.y = clampf(pos.y, 20.0, 700.0)
	queue_redraw()

func _draw() -> void:
	draw_rect(Rect2(0, 0, 1280, 720), Color(0.1, 0.2, 0.4))
	draw_rect(Rect2(0, 620, 1280, 100), Color(0.2, 0.6, 0.3))
	draw_rect(Rect2(pos.x - 20, pos.y - 20, 40, 40), Color(0.9, 0.3, 0.2))
	draw_circle(Vector2(640 + cos(t) * 200, 300 + sin(t) * 80), 30, Color(1, 0.9, 0.2))
