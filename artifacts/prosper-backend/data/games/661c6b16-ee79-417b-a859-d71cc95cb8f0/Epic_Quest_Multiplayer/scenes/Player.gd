extends CharacterBody2D

signal player_died
signal player_attacked(direction: Vector2)

@export var speed: float = 200.0
@export var damage: int = 10

var is_attacking: bool = false
var direction: Vector2 = Vector2.RIGHT

func _physics_process(delta: float) -> void:
	var input_dir = Input.get_vector("move_left", "move_right", "move_up", "move_down")
	direction = input_dir.normalized()
	velocity = direction * speed
	
	move_and_slide()
	
	if Input.is_action_just_pressed("attack") and not is_attacking:
		attack()

func attack() -> void:
	is_attacking = true
	player_attacked.emit(direction)
	await get_tree().create_timer(0.3).timeout
	is_attacking = false

func take_damage(amount: int) -> void:
	GameManager.take_damage(amount)
	if GameManager.player_stats["hp"] <= 0:
		player_died.emit()
		queue_free()

func _input(event: InputEvent) -> void:
	if event.is_action_pressed("interact"):
		var nearest_npc = get_nearest_interactable()
		if nearest_npc:
			nearest_npc.interact()

func get_nearest_interactable() -> Node:
	var closest: Node = null
	var min_dist = 100.0
	for child in get_children():
		if child is Area2D and child.name == "Hitbox":
			continue
		if child.has_method("is_interactable"):
			var dist = global_position.distance_to(child.global_position)
			if dist < min_dist:
				min_dist = dist
				closest = child
	return closest