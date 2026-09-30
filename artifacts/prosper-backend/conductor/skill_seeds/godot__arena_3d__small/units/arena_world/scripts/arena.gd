extends Node3D
class_name Arena
# The arena: floor, walls, pillars, lights, fog and sky. Also the collision helper every mover uses.

const HALF: float = 30.0
const PILLAR_RADIUS: float = 2.0
const PILLARS: Array = [
	Vector2(-12, -10), Vector2(12, -10), Vector2(-12, 10), Vector2(12, 10), Vector2(0, 0),
	Vector2(0, -20), Vector2(0, 20), Vector2(-22, 0), Vector2(22, 0),
]


func _ready() -> void:
	_environment()
	_floor()
	_walls()
	_pillars()


func _environment() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.02, 0.025, 0.06)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.36, 0.46, 0.85)
	env.ambient_light_energy = 0.8
	env.fog_enabled = true
	env.fog_light_color = Color(0.02, 0.025, 0.06)
	env.fog_density = 0.012
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-55, 35, 0)
	sun.light_color = Color(0.75, 0.83, 1.0)
	sun.light_energy = 1.4
	sun.shadow_enabled = true
	add_child(sun)


func _grid_texture() -> ImageTexture:
	var img := Image.create(256, 256, false, Image.FORMAT_RGB8)
	img.fill(Color(0.05, 0.07, 0.2))
	for i in range(256):
		for t in range(3):
			img.set_pixel(i, t, Color(0.17, 0.3, 1.0))
			img.set_pixel(t, i, Color(0.17, 0.3, 1.0))
		if i % 64 == 0:
			for j in range(256):
				img.set_pixel(i, j, Color(0.09, 0.15, 0.48))
				img.set_pixel(j, i, Color(0.09, 0.15, 0.48))
	return ImageTexture.create_from_image(img)


func _floor() -> void:
	var m := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(HALF * 2.0, HALF * 2.0)
	m.mesh = plane
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = _grid_texture()
	mat.uv1_scale = Vector3(HALF / 4.0, HALF / 4.0, 1.0)
	mat.roughness = 0.55
	mat.metallic = 0.3
	m.material_override = mat
	add_child(m)


func _walls() -> void:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.1, 0.14, 0.32)
	mat.emission_enabled = true
	mat.emission = Color(0.04, 0.12, 0.4)
	mat.metallic = 0.6
	mat.roughness = 0.4
	var trim := StandardMaterial3D.new()
	trim.albedo_color = Color(0.2, 0.88, 1.0)
	trim.emission_enabled = true
	trim.emission = Color(0.2, 0.88, 1.0)
	trim.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	for spec in [[0.0, -HALF, HALF * 2.0 + 2.0, 1.0], [0.0, HALF, HALF * 2.0 + 2.0, 1.0], [-HALF, 0.0, 1.0, HALF * 2.0], [HALF, 0.0, 1.0, HALF * 2.0]]:
		var w := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3(spec[2], 3.0, spec[3])
		w.mesh = box
		w.material_override = mat
		w.position = Vector3(spec[0], 1.5, spec[1])
		add_child(w)
		var s := MeshInstance3D.new()
		var sb := BoxMesh.new()
		sb.size = Vector3(spec[2] + 0.02, 0.12, spec[3] + 0.02)
		s.mesh = sb
		s.material_override = trim
		s.position = Vector3(spec[0], 3.05, spec[1])
		add_child(s)


func _pillars() -> void:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.16, 0.23, 0.47)
	mat.emission_enabled = true
	mat.emission = Color(0.08, 0.16, 0.53)
	mat.metallic = 0.7
	mat.roughness = 0.35
	var ring := StandardMaterial3D.new()
	ring.albedo_color = Color(1.0, 0.25, 0.64)
	ring.emission_enabled = true
	ring.emission = Color(1.0, 0.25, 0.64)
	ring.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	for p in PILLARS:
		var c := MeshInstance3D.new()
		var cyl := CylinderMesh.new()
		cyl.top_radius = 1.6
		cyl.bottom_radius = 1.9
		cyl.height = 5.0
		c.mesh = cyl
		c.material_override = mat
		c.position = Vector3(p.x, 2.5, p.y)
		add_child(c)
		var t := MeshInstance3D.new()
		var torus := TorusMesh.new()
		torus.inner_radius = 1.7
		torus.outer_radius = 1.85
		t.mesh = torus
		t.material_override = ring
		t.position = Vector3(p.x, 4.6, p.y)
		add_child(t)


# Push a circle out of the pillars and back inside the walls. Static so any unit can call Arena.resolve().
static func resolve(pos: Vector3, radius: float) -> Vector3:
	var out: Vector3 = pos
	var lim: float = HALF - 1.2 - radius
	out.x = clampf(out.x, -lim, lim)
	out.z = clampf(out.z, -lim, lim)
	for p in PILLARS:
		var dx: float = out.x - p.x
		var dz: float = out.z - p.y
		var d: float = sqrt(dx * dx + dz * dz)
		var need: float = PILLAR_RADIUS + radius
		if d < need and d > 0.0001:
			out.x = p.x + dx / d * need
			out.z = p.y + dz / d * need
	return out
