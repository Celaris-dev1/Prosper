extends CharacterBody2D

signal health_changed(current_hp: int, max_hp: int)
signal shield_changed(current_shield: int, max_shield: int)
signal player_died()

@export var move_speed: float = 300.0
@export var rotation_speed: float = 4.0

var current_hp: int = 100
var max_hp: int = 100
var current_shield: int = 50
var max_shield: int = 50

var weapon_slots: Array[Node2D] = []
var last_shot_time: float = 0.0

func _ready() -> void:
	weapon_slots = [$WeaponSlotLeft, $WeaponSlotRight]
	_update_stats()
	$CollisionShape2D.shape.radius = 20.0

func _update_stats() -> void:
	current_hp = GameManager.selected_ship_class.max_health
	max_hp = current_hp
	current_shield = GameManager.selected_ship_class.shield_capacity
	max_shield = current_shield
	health_changed.emit(current_hp, max_hp)
	shield_changed.emit(current_shield, max_shield)

func _physics_process(delta: float) -> void:
	if GameManager.is_paused:
		return

	var input_dir := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	
	if input_dir.length() > 0:
		velocity = input_dir.normalized() * move_speed
		rotation = input_dir.angle()
	else:
		velocity.x = lerp(velocity.x, 0, 0.1)
		velocity.y = lerp(velocity.y, 0, 0.1)
	
	move_and_slide()
	
	if Input.is_action_just_pressed("shoot"):
		_fire_weapons()

func _fire_weapons() -> void:
	var now := Time.get_ticks_msec() / 1000.0
	for slot in weapon_slots:
		if slot.has_node("WeaponData"):
			var weapon := slot.get_node("WeaponData").data
			if now - last_shot_time >= weapon.fire_rate:
				last_shot_time = now
				_spawn_projectile(slot.position, rotation, weapon)

func _spawn_projectile(position: Vector2, angle: float, weapon: WeaponData) -> void:
	var proj_scene := preload("res://scenes/Weapons/Projectile.tscn") # Assuming Projectile exists or placeholder
	# Simplified for scaffolding: Emit signal or create simple visual
	var projectile = Node2D.new()
	projectile.position = position
	projectile.rotation = angle
	projectile.set_meta("damage", weapon.damage)
	projectile.set_meta("speed", weapon.projectile_speed)
	add_child(projectile)
	
	# Simple movement logic for projectile (independent of player body)
	var dir = Vector2(cos(angle), sin(angle))
	var tween = create_tween()
	tween.tween_property(projectile, "position", position + dir * 1000, 2.0)
	tween.tween_callback(projectile.queue_free)

func take_damage(amount: int) -> void:
	if current_shield > 0:
		current_shield -= amount
		shield_changed.emit(current_shield, max_shield)
		if current_shield < 0:
			current_hp += current_shield
			current_shield = 0
			shield_changed.emit(0, max_shield)
	else:
		current_hp -= amount
	
	health_changed.emit(current_hp, max_hp)
	
	if current_hp <= 0:
		player_died.emit()
		GameManager.end_game(false)