extends Node3D
# Drone waves. Wave n spawns n + 2 homing drones on the arena edge; five waves clear the arena.

const WAVES_TO_WIN: int = 5
const HIT_RADIUS: float = 1.25

class Drone extends CharacterBody3D:
	var hp: int = 2
	var speed: float = 3.5
	var flash: float = 0.0
	var core: MeshInstance3D
	var mat: StandardMaterial3D

var _time: float = 0.0
var _delay: float = 0.0
var _running: bool = false


func _ready() -> void:
	Events.start_requested.connect(_on_start)
	Events.player_died.connect(func(_s: int, _w: int) -> void: _stop())


func _on_start() -> void:
	_clear()
	_running = true
	_delay = 0.0
	Events.set_wave(0)
	_spawn_wave()


func _stop() -> void:
	_running = false
	_clear()


func _clear() -> void:
	for e in get_tree().get_nodes_in_group("enemy"):
		e.queue_free()
	for b in get_tree().get_nodes_in_group("bolt"):
		b.queue_free()


func _spawn_wave() -> void:
	var wave: int = Events.wave + 1
	Events.set_wave(wave)
	var n: int = wave + 2
	for i in range(n):
		var a: float = float(i) / float(n) * TAU + randf() * 0.4
		var d := Drone.new()
		d.name = "Drone%d_%d" % [wave, i]
		d.hp = 2 + wave / 3
		d.speed = 3.2 + wave * 0.25 + randf() * 0.8
		d.add_to_group("enemy")
		d.mat = StandardMaterial3D.new()
		d.mat.albedo_color = Color(1.0, 0.23, 0.36)
		d.mat.emission_enabled = true
		d.mat.emission = Color(0.48, 0.04, 0.15)
		d.mat.metallic = 0.5
		d.mat.roughness = 0.35
		d.core = MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = 0.9
		sm.height = 1.8
		sm.radial_segments = 4
		sm.rings = 2
		d.core.mesh = sm
		d.core.material_override = d.mat
		d.add_child(d.core)
		var eye := MeshInstance3D.new()
		var em := SphereMesh.new()
		em.radius = 0.22
		em.height = 0.44
		eye.mesh = em
		var emat := StandardMaterial3D.new()
		emat.albedo_color = Color(1.0, 0.88, 0.29)
		emat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		eye.material_override = emat
		eye.position = Vector3(0, 0, 0.75)
		d.add_child(eye)
		add_child(d)
		d.global_position = Vector3(cos(a) * 26.0, 1.6, sin(a) * 26.0)


func _physics_process(delta: float) -> void:
	_time += delta
	var player: Node = get_tree().get_first_node_in_group("player")
	if not _running or not (player is ArenaPlayer):
		return
	var p: ArenaPlayer = player as ArenaPlayer
	for node in get_tree().get_nodes_in_group("enemy"):
		var e: Drone = node as Drone
		var to: Vector3 = p.global_position - e.global_position
		to.y = 0.0
		var dist: float = maxf(to.length(), 0.001)
		var np: Vector3 = e.global_position + to / dist * e.speed * delta
		np = Arena.resolve(np, 0.8)
		np.y = 1.6 + sin(_time * 2.4 + np.x) * 0.3
		e.global_position = np
		e.rotation.y = atan2(to.x, to.z)
		e.core.rotation.x += delta * 2.0
		e.core.rotation.z += delta * 1.3
		e.flash -= delta
		e.mat.emission_energy_multiplier = 3.0 if e.flash > 0.0 else 1.0
		if dist < 1.7 and p.global_position.y < 2.2:
			p.hurt(12)
	_resolve_hits()
	if get_tree().get_nodes_in_group("enemy").is_empty() and _running:
		_delay += delta
		if _delay > 1.4:
			_delay = 0.0
			if Events.wave >= WAVES_TO_WIN:
				_running = false
				Events.arena_cleared.emit(Events.score, Events.wave)
			else:
				_spawn_wave()


func _resolve_hits() -> void:
	for bn in get_tree().get_nodes_in_group("bolt"):
		var b: Node3D = bn as Node3D
		for en in get_tree().get_nodes_in_group("enemy"):
			var e: Drone = en as Drone
			if e.is_queued_for_deletion() or b.is_queued_for_deletion():
				continue
			if b.global_position.distance_to(e.global_position) < HIT_RADIUS:
				b.queue_free()
				e.hp -= 1
				e.flash = 0.1
				if e.hp <= 0:
					e.remove_from_group("enemy")
					e.queue_free()
					Events.add_score(100)
				break
