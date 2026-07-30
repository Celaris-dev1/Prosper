extends Area2D

@export var damage: float = 10.0
@export var speed: float = 400.0
@export var color: Color = Color.WHITE

var lifetime: float = 3.0

func _ready() -> void:
	$Sprite.modulate = color
	get_tree().create_timer(lifetime).timeout.connect(queue_free)

func _process(delta: float) -> void:
	position += velocity * delta

func _enter_tree() -> void:
	velocity = transform.basis.x * speed

func _on_body_entered(body: Node2D) -> void:
	if body.has_method("take_damage"):
		body.take_damage(damage)
	queue_free()
```