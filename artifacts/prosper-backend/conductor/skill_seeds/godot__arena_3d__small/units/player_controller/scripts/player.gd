extends CharacterBody3D
class_name ArenaPlayer
# The player: WASD relative to the camera, E jumps, Space or click fires an auto-aimed bolt.

const SPEED: float = 9.0
const JUMP: float = 8.5
const GRAVITY: float = 24.0
const FIRE_COOLDOWN: float = 0.2
const BOLT_SPEED: float = 42.0

var vy: float = 0.0
var cool: float = 0.0
var hurt_t: float = 0.0
var health: int = 100
var active: bool = false
var facing: float = 0.0
var bolts: Array = []
var _bolt_mesh: CapsuleMesh
var rig: Node3D
var arm: Node3D
var ring_disc: MeshInstance3D
var legs: Array = []
var flames: Array = []
var walk: float = 0.0
var recoil: float = 0.0
var _t: float = 0.0
var _bolt_mat: StandardMaterial3D


func _ready() -> void:
	add_to_group("player")
	_build_mech()
	_bolt_mesh = CapsuleMesh.new()
	_bolt_mesh.radius = 0.09
	_bolt_mesh.height = 1.0
	_bolt_mat = Fx.emissive(Color(1.0, 0.96, 0.78), 3.0)
	visible = false
	Events.start_requested.connect(_on_start)


func _part(mesh: Mesh, mat: Material, pos: Vector3, parent: Node3D) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = mesh
	m.material_override = mat
	m.position = pos
	parent.add_child(m)
	return m


# Hover-mech: steel torso, visor head, shoulder pods, a gun arm, a glowing core and thrusters.
func _build_mech() -> void:
	var steel: StandardMaterial3D = Fx.metal(Color(0.6, 0.66, 0.76), 0.7, 0.34)
	var dark: StandardMaterial3D = Fx.metal(Color(0.08, 0.1, 0.17), 0.7, 0.45)
	var accent: StandardMaterial3D = Fx.emissive(Color(0.15, 0.9, 1.0), 1.6)
	var visor: StandardMaterial3D = Fx.emissive(Color(0.15, 0.9, 1.0), 1.2)
	rig = Node3D.new()
	rig.scale = Vector3.ONE * 1.35
	add_child(rig)
	var torso := CapsuleMesh.new()
	torso.radius = 0.42
	torso.height = 1.5
	_part(torso, steel, Vector3(0, 1.15, 0), rig)
	var hips := BoxMesh.new()
	hips.size = Vector3(0.62, 0.3, 0.42)
	_part(hips, dark, Vector3(0, 0.72, 0), rig)
	var chest := BoxMesh.new()
	chest.size = Vector3(0.5, 0.26, 0.12)
	_part(chest, accent, Vector3(0, 1.3, 0.38), rig)
	var head := SphereMesh.new()
	head.radius = 0.3
	head.height = 0.6
	_part(head, steel, Vector3(0, 1.78, 0), rig)
	var vb := BoxMesh.new()
	vb.size = Vector3(0.42, 0.14, 0.2)
	_part(vb, visor, Vector3(0, 1.8, 0.23), rig)
	for side in [-1.0, 1.0]:
		var pod := SphereMesh.new()
		pod.radius = 0.22
		pod.height = 0.44
		_part(pod, steel, Vector3(side * 0.62, 1.42, 0), rig)
		var halo := TorusMesh.new()
		halo.inner_radius = 0.22
		halo.outer_radius = 0.25
		var h: MeshInstance3D = _part(halo, accent, Vector3(side * 0.62, 1.42, 0), rig)
		h.rotation_degrees = Vector3(0, 0, 90)
		var leg := Node3D.new()
		leg.position = Vector3(side * 0.22, 0.6, 0)
		rig.add_child(leg)
		var cyl := CylinderMesh.new()
		cyl.top_radius = 0.11
		cyl.bottom_radius = 0.09
		cyl.height = 0.55
		_part(cyl, dark, Vector3(0, -0.25, 0), leg)
		var foot := BoxMesh.new()
		foot.size = Vector3(0.2, 0.1, 0.34)
		_part(foot, steel, Vector3(0, -0.55, 0.06), leg)
		legs.append({"node": leg, "side": side})
	arm = Node3D.new()
	arm.position = Vector3(0.66, 1.25, 0.1)
	rig.add_child(arm)
	var fore := BoxMesh.new()
	fore.size = Vector3(0.16, 0.16, 0.5)
	_part(fore, dark, Vector3(0, 0, 0.25), arm)
	var gun := BoxMesh.new()
	gun.size = Vector3(0.18, 0.2, 0.75)
	_part(gun, steel, Vector3(0, 0, 0.45), arm)
	var barrel := CylinderMesh.new()
	barrel.top_radius = 0.05
	barrel.bottom_radius = 0.05
	barrel.height = 0.35
	var b: MeshInstance3D = _part(barrel, accent, Vector3(0, 0, 0.98), arm)
	b.rotation_degrees = Vector3(90, 0, 0)
	var pack := BoxMesh.new()
	pack.size = Vector3(0.5, 0.6, 0.26)
	_part(pack, dark, Vector3(0, 1.2, -0.42), rig)
	for side in [-1.0, 1.0]:
		var nozzle := CylinderMesh.new()
		nozzle.top_radius = 0.0
		nozzle.bottom_radius = 0.11
		nozzle.height = 0.3
		_part(nozzle, accent, Vector3(side * 0.14, 0.82, -0.46), rig)
		var f: MeshInstance3D = Fx.glow(Color(0.15, 0.9, 1.0), 0.7)
		f.position = Vector3(side * 0.14, 0.58, -0.46)
		rig.add_child(f)
		flames.append(f)
	var disc := MeshInstance3D.new()
	var dt := TorusMesh.new()
	dt.inner_radius = 0.8
	dt.outer_radius = 0.95
	disc.mesh = dt
	disc.material_override = Fx.emissive(Color(0.15, 0.9, 1.0), 1.8)
	disc.scale = Vector3(1, 0.03, 1)
	disc.position.y = 0.03
	disc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(disc)
	ring_disc = disc
	var blob := MeshInstance3D.new()
	var bq := QuadMesh.new()
	bq.size = Vector2(2.4, 2.4)
	blob.mesh = bq
	var bm := Fx.additive_material(Color(0, 0, 0, 0.0), true)
	bm.blend_mode = BaseMaterial3D.BLEND_MODE_MIX
	bm.billboard_mode = BaseMaterial3D.BILLBOARD_DISABLED
	bm.albedo_color = Color(0, 0, 0, 0.5)
	blob.material_override = bm
	blob.rotation_degrees = Vector3(-90, 0, 0)
	blob.position.y = 0.02
	blob.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(blob)


func _on_start() -> void:
	position = Vector3(0, 0, 8)
	vy = 0.0
	health = 100
	cool = 0.0
	hurt_t = 0.0
	active = true
	visible = true
	for b in bolts:
		if is_instance_valid(b["node"]):
			(b["node"] as Node).queue_free()
	bolts.clear()
	Events.set_health(health)


func hurt(n: int) -> void:
	if not active or hurt_t > 0.0:
		return
	health = maxi(0, health - n)
	hurt_t = 0.6
	Events.set_health(health)
	Events.shake_requested.emit(0.55)
	if health <= 0:
		active = false
		Events.player_died.emit(Events.score, Events.wave)


func _physics_process(delta: float) -> void:
	_move_bolts(delta)
	if not active:
		return
	var ix: float = 0.0
	var iz: float = 0.0
	if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT):
		ix += 1.0
	if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT):
		ix -= 1.0
	if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN):
		iz += 1.0
	if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP):
		iz -= 1.0
	var cam: Camera3D = get_viewport().get_camera_3d()
	var yaw: float = cam.global_rotation.y if cam != null else 0.0
	var dir: Vector3 = Vector3(ix, 0.0, iz)
	if dir.length() > 0.0:
		dir = dir.normalized().rotated(Vector3.UP, yaw)
		position += dir * SPEED * delta
		facing = atan2(dir.x, dir.z)
	rotation.y = lerp_angle(rotation.y, facing, minf(1.0, delta * 14.0))
	if Input.is_physical_key_pressed(KEY_E) and position.y <= 0.001:
		vy = JUMP
	vy -= GRAVITY * delta
	position.y = maxf(0.0, position.y + vy * delta)
	if position.y == 0.0 and vy < 0.0:
		vy = 0.0
	position = Arena.resolve(position, 0.6)
	_animate(delta, dir.length() > 0.0)
	cool -= delta
	hurt_t -= delta
	if (Input.is_physical_key_pressed(KEY_SPACE) or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)) and cool <= 0.0:
		_fire()
		cool = FIRE_COOLDOWN


func _animate(delta: float, moving: bool) -> void:
	_t += delta
	walk += delta * (11.0 if moving else 2.0)
	var swing: float = sin(walk) * 0.55 if moving else 0.0
	for l in legs:
		((l["node"] as Node3D)).rotation.x = swing * (l["side"] as float)
	rig.rotation.x = lerpf(rig.rotation.x, 0.16 if moving else 0.0, minf(1.0, delta * 10.0))
	rig.position.y = 0.08 + sin(_t * 3.0) * 0.04 + absf(sin(walk)) * (0.06 if moving else 0.0)
	for f in flames:
		(f as Node3D).scale = Vector3.ONE * (0.75 + randf() * 0.4 + (0.35 if moving else 0.0))
	recoil = maxf(0.0, recoil - delta * 6.0)
	arm.position.z = 0.1 - recoil * 0.18
	ring_disc.rotate_y(delta * 2.0)
	ring_disc.visible = hurt_t <= 0.0 or int(_t * 20.0) % 2 == 0


func _fire() -> void:
	var dir: Vector3 = Vector3(sin(rotation.y), 0.0, cos(rotation.y))
	var best: Node3D = null
	var best_d: float = 40.0
	for e in get_tree().get_nodes_in_group("enemy"):
		var d: float = (e as Node3D).global_position.distance_to(global_position)
		if d < best_d:
			best_d = d
			best = e as Node3D
	if best != null:
		dir = best.global_position - global_position
		dir.y = 0.0
		dir = dir.normalized()
		facing = atan2(dir.x, dir.z)
	var bolt := MeshInstance3D.new()
	bolt.mesh = _bolt_mesh
	bolt.material_override = _bolt_mat
	bolt.add_to_group("bolt")
	bolt.add_child(Fx.glow(Color(1.0, 0.76, 0.29), 1.7))
	get_tree().current_scene.add_child(bolt)
	var side: Vector3 = Vector3(dir.z, 0.0, -dir.x) * -0.66
	var muzzle: Vector3 = global_position + Vector3(0, 1.3, 0) + dir * 1.25 + side
	bolt.global_position = muzzle
	bolt.look_at(muzzle + dir, Vector3.UP)
	bolt.rotate_object_local(Vector3.RIGHT, PI / 2.0)
	bolts.append({"node": bolt, "dir": dir, "life": 1.3})
	recoil = 1.0
	Fx.flash(get_tree().current_scene, muzzle, Color(1.0, 0.82, 0.48), 2.4)


func _move_bolts(delta: float) -> void:
	for i in range(bolts.size() - 1, -1, -1):
		var b: Dictionary = bolts[i]
		var n: Node3D = b["node"] as Node3D
		if not is_instance_valid(n):
			bolts.remove_at(i)
			continue
		n.global_position += (b["dir"] as Vector3) * BOLT_SPEED * delta
		b["life"] = (b["life"] as float) - delta
		if (b["life"] as float) <= 0.0 or absf(n.global_position.x) > 31.0 or absf(n.global_position.z) > 31.0:
			n.queue_free()
			bolts.remove_at(i)
