extends Node3D
# Drone waves. Wave n spawns n + 2 homing gyroscope drones on the arena edge; five waves clear the arena.

const WAVES_TO_WIN: int = 5
const HIT_RADIUS: float = 1.35

class Drone extends CharacterBody3D:
	var hp: int = 2
	var speed: float = 3.5
	var flash: float = 0.0
	var body: MeshInstance3D
	var core_mat: StandardMaterial3D
	var ring1: MeshInstance3D
	var ring2: MeshInstance3D
	var halo: MeshInstance3D

var _time: float = 0.0
var _delay: float = 0.0
var _running: bool = false
var _shell_mat: StandardMaterial3D
var _shell_mesh: ArrayMesh
var _ring_mesh: TorusMesh
var _spike_mesh: CylinderMesh


func _ready() -> void:
	_shell_mat = Fx.metal(Color(0.14, 0.16, 0.24), 0.85, 0.32)
	_shell_mesh = Fx.icosphere(0.85)
	_ring_mesh = TorusMesh.new()
	_ring_mesh.inner_radius = 1.1
	_ring_mesh.outer_radius = 1.2
	_spike_mesh = CylinderMesh.new()
	_spike_mesh.top_radius = 0.0
	_spike_mesh.bottom_radius = 0.12
	_spike_mesh.height = 0.55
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


func _make_drone(wave: int, index: int, hot: bool) -> Drone:
	var d := Drone.new()
	d.name = "Drone%d_%d" % [wave, index]
	d.hp = 2 + wave / 3
	d.speed = 3.2 + wave * 0.25 + randf() * 0.8
	d.add_to_group("enemy")
	d.core_mat = Fx.emissive(Color(1.0, 0.23, 0.11), 2.4)
	d.body = MeshInstance3D.new()
	d.body.mesh = _shell_mesh
	d.body.material_override = _shell_mat
	d.add_child(d.body)
	var core := MeshInstance3D.new()
	var cm := SphereMesh.new()
	cm.radius = 0.42
	cm.height = 0.84
	core.mesh = cm
	core.material_override = d.core_mat
	d.add_child(core)
	var ring_col: Color = Color(1.0, 0.69, 0.18) if hot else Color(1.0, 0.18, 0.6)
	var ring_mat: StandardMaterial3D = Fx.emissive(ring_col, 2.2)
	d.ring1 = MeshInstance3D.new()
	d.ring1.mesh = _ring_mesh
	d.ring1.material_override = ring_mat
	d.add_child(d.ring1)
	d.ring2 = MeshInstance3D.new()
	d.ring2.mesh = _ring_mesh
	d.ring2.material_override = ring_mat
	d.ring2.rotation_degrees = Vector3(90, 0, 0)
	d.add_child(d.ring2)
	for i in range(4):
		var a: float = float(i) / 4.0 * TAU
		var sp := MeshInstance3D.new()
		sp.mesh = _spike_mesh
		sp.material_override = _shell_mat
		sp.position = Vector3(cos(a) * 0.95, 0.0, sin(a) * 0.95)
		sp.rotation = Vector3(sin(a) * PI / 2.0, 0.0, -cos(a) * PI / 2.0)
		d.add_child(sp)
	d.halo = Fx.glow(Color(1.0, 0.23, 0.11), 3.4)
	d.add_child(d.halo)
	return d


func _spawn_wave() -> void:
	var wave: int = Events.wave + 1
	Events.set_wave(wave)
	var n: int = wave + 2
	for i in range(n):
		var a: float = float(i) / float(n) * TAU + randf() * 0.4
		var d: Drone = _make_drone(wave, i, wave >= 3 and i % 2 == 0)
		add_child(d)
		d.global_position = Vector3(cos(a) * 26.0, 1.7, sin(a) * 26.0)
		Fx.ring(self, d.global_position, Color(1.0, 0.18, 0.6), 3.2)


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
		np.y = 1.7 + sin(_time * 2.4 + np.x) * 0.3
		e.global_position = np
		e.rotation.y = atan2(to.x, to.z)
		e.body.rotation.x += delta * 0.7
		e.ring1.rotate_y(delta * 2.6)
		e.ring2.rotate_z(delta * 2.1)
		e.flash -= delta
		e.core_mat.emission_energy_multiplier = 6.0 if e.flash > 0.0 else 2.4 + sin(_time * 6.0 + np.x) * 0.5
		e.halo.scale = Vector3.ONE * (1.0 + sin(_time * 5.0 + np.z) * 0.12)
		if dist < 1.9 and p.global_position.y < 2.2:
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
	var root: Node = get_tree().current_scene
	for bn in get_tree().get_nodes_in_group("bolt"):
		var b: Node3D = bn as Node3D
		for en in get_tree().get_nodes_in_group("enemy"):
			var e: Drone = en as Drone
			if e.is_queued_for_deletion() or b.is_queued_for_deletion():
				continue
			if b.global_position.distance_to(e.global_position) < HIT_RADIUS:
				Fx.burst(root, b.global_position, Color(1.0, 0.82, 0.48), 10, 5.0)
				b.queue_free()
				e.hp -= 1
				e.flash = 0.1
				if e.hp <= 0:
					e.remove_from_group("enemy")
					Fx.burst(root, e.global_position, Color(1.0, 0.35, 0.24), 60, 10.0)
					Fx.flash(root, e.global_position, Color(1.0, 0.63, 0.38), 6.0)
					Events.shake_requested.emit(0.35)
					e.queue_free()
					Events.add_score(100)
				break
