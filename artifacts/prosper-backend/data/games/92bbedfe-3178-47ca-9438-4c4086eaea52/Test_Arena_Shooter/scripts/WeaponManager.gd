extends Node

signal weapon_fired(shooter: Player, origin: Vector3, direction: Vector3)

func fire_weapon(shooter: Player, origin: Vector3, direction: Vector3) -> bool:
	var raycast_params = RaycastParameters.new()
	raycast_params.exclude = [shooter.character]
	raycast_params.mask = 1
	
	var space_state = get_world_3d().direct_space_state
	var result = space_state.intersect_ray({
		"from": origin,
		"to": origin + direction * Config.WEAPON_RANGE,
		"collision_mask": 1,
		"exclude": [shooter.character]
	})
	
	if result:
		var hit_object = result.collider
		var humanoid = hit_object.find_child("Humanoid")
		
		if humanoid and hit_object != shooter.character:
			humanoid.take_damage(Config.WEAPON_DAMAGE)
			return true
	
	return false

func apply_damage(target: Node, amount: float) -> void:
	var humanoid = target.find_child("Humanoid")
	if humanoid:
		humanoid.take_damage(amount)