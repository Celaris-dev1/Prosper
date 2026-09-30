extends RefCounted
class_name Mech
# The hover-mech model shared by the local player and remote ghosts. build() returns
# {rig, legs, flames, arm}; animate() drives the walk / hover / thruster animation.


static func _part(mesh: Mesh, mat: Material, pos: Vector3, parent: Node3D) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = mesh
	m.material_override = mat
	m.position = pos
	parent.add_child(m)
	return m


static func build(accent_color: Color = Color(0.15, 0.9, 1.0)) -> Dictionary:
	var legs: Array = []
	var flames: Array = []
	var steel: StandardMaterial3D = Fx.metal(Color(0.6, 0.66, 0.76), 0.7, 0.34)
	var dark: StandardMaterial3D = Fx.metal(Color(0.08, 0.1, 0.17), 0.7, 0.45)
	var accent: StandardMaterial3D = Fx.emissive(accent_color, 1.6)
	var visor: StandardMaterial3D = Fx.emissive(accent_color, 1.2)
	var rig := Node3D.new()
	rig.scale = Vector3.ONE * 1.35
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
	var arm := Node3D.new()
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
		var f: MeshInstance3D = Fx.glow(accent_color, 0.7)
		f.position = Vector3(side * 0.14, 0.58, -0.46)
		rig.add_child(f)
		flames.append(f)
	return {"rig": rig, "legs": legs, "flames": flames, "arm": arm}


# One animation step. moving: legs swing and the body leans into the run; t is a running clock.
static func animate(m: Dictionary, delta: float, moving: bool, t: float, walk: float) -> void:
	var rig: Node3D = m["rig"]
	var swing: float = sin(walk) * 0.55 if moving else 0.0
	for l in m["legs"]:
		(l["node"] as Node3D).rotation.x = swing * (l["side"] as float)
	rig.rotation.x = lerpf(rig.rotation.x, 0.16 if moving else 0.0, minf(1.0, delta * 10.0))
	rig.position.y = 0.08 + sin(t * 3.0) * 0.04 + absf(sin(walk)) * (0.06 if moving else 0.0)
	for f in m["flames"]:
		(f as Node3D).scale = Vector3.ONE * (0.75 + randf() * 0.4 + (0.35 if moving else 0.0))
