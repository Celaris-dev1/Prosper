class_name ItemData
extends Resource

@export var name: String = "Sword"
@export var description: String = "A basic weapon."
@export var icon: Texture2D
@export var type: String = "weapon"
@export var stats: Dictionary = {}
@export var value: int = 10

func _to_string() -> String:
	return "%s (%s)" % [name, type]
```