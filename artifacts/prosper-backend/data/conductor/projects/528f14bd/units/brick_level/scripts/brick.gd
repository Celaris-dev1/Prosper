extends Area2D

class_name Brick

signal brick_hit

@export var color: Color
@export var size: Vector2 = Vector2(2, 1)
@export var points: int = 100

var is_destroyed: bool = false

func _ready():
	$CollisionShape2D.shape.size = size
	$Sprite2D.texture = _create_brick_texture()
	$Sprite2D.modulate = color

func _create_brick_texture() -> Texture2D:
	var image = Image.create(size.x * 16, size.y * 16, false, Image.FORMAT_RGBA8)
	image.fill(Color.WHITE)
	var texture = ImageTexture.create_from_image(image)
	return texture

func _on_body_entered(body):
	if body.is_in_group("ball") and not is_destroyed:
		is_destroyed = true
		queue_free()
		brick_hit.emit()

func destroy():
	is_destroyed = true
	queue_free()