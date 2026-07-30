extends CharacterBody3D

var target: Node
var health: float = Config.ENEMY_HEALTH
var damage: float = Config.ENEMY_DAMAGE
var move_speed: float = Config.ENEMY_SPEED
var path: PoolVector3Array = []

func _ready():
	target = null

func _physics_process(delta: float) -> void:
	if not target or not target.is_inside_tree():
		queue_free()
		return
	
	var distance = global_position.distance_to(target.global_position)
	
	if distance > 5:
		move_towards_target(delta)
	else:
		attack()

func move_towards_target(delta: float) -> void:
	var nav_agent = NavigationServer3D.get_singleton()
	var map = nav_agent.map_get_map(get_world_3d().navigation_map)
	var path_result = nav_agent.map_get_path(map, global_position, target.global_position)
	
	if path_result.size() > 1:
		var next_pos = path_result[1]
		var direction = (next_pos - global_position).normalized()
		velocity = direction * move_speed
		look_at(next_pos)
	
	move_and_slide()

func attack() -> void:
	var player = target.get_parent()
	if player and player.has_method("take_damage"):
		player.take_damage(damage)

func take_damage(amount: float) -> void:
	health -= amount
	if health <= 0:
		queue_free()
		GameEvents.enemy_killed.emit()