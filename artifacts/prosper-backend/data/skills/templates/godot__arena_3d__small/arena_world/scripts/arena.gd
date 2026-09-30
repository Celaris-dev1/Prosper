extends Node3D
class_name Arena
# The arena: starry sky with a ringed planet, reflective floor with a glowing grid, walls with light
# strips, pillars, corner towers with coloured lights, and drifting dust. Also the collision helper
# every mover uses (Arena.resolve).

const HALF: float = 30.0
const PILLAR_RADIUS: float = 2.0
const PILLARS: Array = [
	Vector2(-12, -10), Vector2(12, -10), Vector2(-12, 10), Vector2(12, 10), Vector2(0, 0),
	Vector2(0, -20), Vector2(0, 20), Vector2(-22, 0), Vector2(22, 0),
]
const CYAN: Color = Color(0.15, 0.9, 1.0)
const MAGENTA: Color = Color(1.0, 0.18, 0.6)
const AMBER: Color = Color(1.0, 0.69, 0.18)

var _t: float = 0.0
var _pulse: Array = []
var _spin: Array = []


func _ready() -> void:
	_environment()
	_sky_bodies()
	_floor()
	_walls()
	_pillars()
	_towers()
	_dust()


func _process(delta: float) -> void:
	_t += delta
	for e in _pulse:
		var n: Node3D = e["node"] as Node3D
		n.scale = Vector3.ONE * (1.0 + 0.12 * sin(_t * 2.2 + (e["phase"] as float)))
	for n in _spin:
		(n as Node3D).rotate_y(delta * 1.6)


func _sky_texture() -> ImageTexture:
	var w: int = 512
	var h: int = 256
	var img := Image.create(w, h, false, Image.FORMAT_RGB8)
	for y in range(h):
		var f: float = float(y) / float(h - 1)        # 0 = zenith, 1 = nadir
		var c: Color
		if f < 0.5:
			var k: float = f / 0.5
			c = Color(0.01, 0.01, 0.05).lerp(Color(0.16, 0.06, 0.31), smoothstep(0.0, 1.0, k))
			if k > 0.75:
				c = c.lerp(Color(0.05, 0.42, 0.52), (k - 0.75) / 0.25)
		else:
			c = Color(0.05, 0.42, 0.52).lerp(Color(0.02, 0.02, 0.06), (f - 0.5) / 0.3)
		img.fill_rect(Rect2i(0, y, w, 1), c)
	for i in range(420):
		var x: int = randi() % w
		var y: int = randi() % int(h * 0.42)
		var b: float = randf_range(0.5, 1.0)
		img.set_pixel(x, y, Color(b, b, 1.0))
	return ImageTexture.create_from_image(img)


func _environment() -> void:
	var sky_mat := PanoramaSkyMaterial.new()
	sky_mat.panorama = _sky_texture()
	var sky := Sky.new()
	sky.sky_material = sky_mat
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.42, 0.45, 0.85)
	env.ambient_light_energy = 0.55
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.fog_enabled = true
	env.fog_light_color = Color(0.08, 0.04, 0.17)
	env.fog_density = 0.011
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.05
	env.glow_enabled = true
	env.glow_intensity = 0.7
	env.glow_strength = 1.0
	env.glow_bloom = 0.08
	env.glow_hdr_threshold = 0.9
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-52, -38, 0)
	sun.light_color = Color(1.0, 0.85, 1.0)
	sun.light_energy = 1.3
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	add_child(sun)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-18, 140, 0)
	rim.light_color = CYAN
	rim.light_energy = 0.7
	add_child(rim)


func _sky_bodies() -> void:
	var pimg := Image.create(128, 64, false, Image.FORMAT_RGB8)
	var bands: Array = [Color(1.0, 0.48, 0.72), Color(0.7, 0.24, 1.0), Color(0.25, 0.17, 1.0), Color(0.1, 0.06, 0.44)]
	for y in range(64):
		var c: Color = (bands[mini(3, y / 16)] as Color)
		if y % 14 < 4:
			c = c.lightened(0.18)
		pimg.fill_rect(Rect2i(0, y, 128, 1), c)
	var planet := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 26.0
	sm.height = 52.0
	planet.mesh = sm
	var pm := StandardMaterial3D.new()
	pm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	pm.albedo_texture = ImageTexture.create_from_image(pimg)
	pm.disable_fog = true
	planet.material_override = pm
	planet.position = Vector3(-70, 62, -120)
	planet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(planet)
	var ring := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 38.0
	tm.outer_radius = 52.0
	ring.mesh = tm
	var rm := StandardMaterial3D.new()
	rm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	rm.albedo_color = Color(1.0, 0.6, 0.85, 0.5)
	rm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	rm.disable_fog = true
	ring.material_override = rm
	ring.position = planet.position
	ring.scale = Vector3(1, 0.03, 1)
	ring.rotation_degrees = Vector3(24, 17, 0)
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(ring)
	var moon := MeshInstance3D.new()
	var mm := SphereMesh.new()
	mm.radius = 7.0
	mm.height = 14.0
	moon.mesh = mm
	var mmat := StandardMaterial3D.new()
	mmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mmat.albedo_color = Color(0.62, 0.95, 1.0)
	mmat.disable_fog = true
	moon.material_override = mmat
	moon.position = Vector3(95, 48, -80)
	moon.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(moon)
	var halo: MeshInstance3D = Fx.glow(CYAN, 34.0)
	halo.position = moon.position
	add_child(halo)


func _floor() -> void:
	var size: int = 512
	var base := Image.create(size, size, false, Image.FORMAT_RGB8)
	base.fill(Color(0.035, 0.05, 0.11))
	var glow_img := Image.create(size, size, false, Image.FORMAT_RGB8)
	glow_img.fill(Color.BLACK)
	for i in range(0, size + 1, 64):
		glow_img.fill_rect(Rect2i(clampi(i - 2, 0, size - 4), 0, 4, size), CYAN)
		glow_img.fill_rect(Rect2i(0, clampi(i - 2, 0, size - 4), size, 4), CYAN)
	for i in range(32, size, 64):
		glow_img.fill_rect(Rect2i(i - 1, 0, 2, size), Color(0.05, 0.35, 0.42))
		glow_img.fill_rect(Rect2i(0, i - 1, size, 2), Color(0.05, 0.35, 0.42))
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = ImageTexture.create_from_image(base)
	mat.emission_enabled = true
	mat.emission_texture = ImageTexture.create_from_image(glow_img)
	mat.emission_energy_multiplier = 0.9
	mat.metallic = 0.85
	mat.roughness = 0.3
	mat.uv1_scale = Vector3(HALF / 8.0, HALF / 8.0, 1.0)
	var m := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(HALF * 2.0, HALF * 2.0)
	m.mesh = plane
	m.material_override = mat
	add_child(m)
	for spec in [[7.0, 7.25, MAGENTA], [11.0, 11.15, CYAN]]:
		var r := MeshInstance3D.new()
		var tor := TorusMesh.new()
		tor.inner_radius = spec[0]
		tor.outer_radius = spec[1]
		tor.rings = 48
		r.mesh = tor
		r.material_override = Fx.emissive(spec[2] as Color, 2.0)
		r.scale = Vector3(1, 0.02, 1)
		r.position.y = 0.03
		r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(r)


func _walls() -> void:
	var panel: StandardMaterial3D = Fx.metal(Color(0.08, 0.1, 0.21), 0.85, 0.35)
	# [centre x, centre z, size x, size z]; the two side walls run along z
	for spec in [[0.0, -HALF, HALF * 2.0 + 2.0, 1.4], [0.0, HALF, HALF * 2.0 + 2.0, 1.4], [-HALF, 0.0, 1.4, HALF * 2.0], [HALF, 0.0, 1.4, HALF * 2.0]]:
		var x: float = spec[0]
		var z: float = spec[1]
		var w: float = spec[2]
		var d: float = spec[3]
		var wall := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3(w, 4.2, d)
		wall.mesh = box
		wall.material_override = panel
		wall.position = Vector3(x, 2.1, z)
		add_child(wall)
		for s in [[4.25, CYAN, 0.14], [0.3, MAGENTA, 0.09], [2.3, Color(0.1, 0.65, 0.75), 0.04]]:
			var strip := MeshInstance3D.new()
			var sb := BoxMesh.new()
			sb.size = Vector3(w + 0.06, s[2], d + 0.06)
			strip.mesh = sb
			strip.material_override = Fx.emissive(s[1] as Color, 2.2)
			strip.position = Vector3(x, s[0], z)
			strip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(strip)
		var along_x: bool = w > d
		var length: float = w if along_x else d
		for i in range(6):
			var t: float = (float(i) + 0.5) / 6.0 - 0.5
			var col: Color = AMBER if i % 2 == 1 else CYAN
			var pyl := MeshInstance3D.new()
			var pb := BoxMesh.new()
			pb.size = Vector3(0.4, 4.6, 0.4)
			pyl.mesh = pb
			pyl.material_override = Fx.emissive(col, 2.4)
			if along_x:
				pyl.position = Vector3(x + t * (length - 8.0), 2.3, z + (1.05 if z < 0.0 else -1.05))
			else:
				pyl.position = Vector3(x + (1.05 if x < 0.0 else -1.05), 2.3, z + t * (length - 8.0))
			pyl.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(pyl)
			var h: MeshInstance3D = Fx.glow(col, 3.4)
			h.position = pyl.position + Vector3(0, 0.9, 0)
			add_child(h)


func _pillars() -> void:
	var body: StandardMaterial3D = Fx.metal(Color(0.15, 0.19, 0.36), 0.8, 0.38)
	var cols: Array = [MAGENTA, CYAN, AMBER]
	for i in range(PILLARS.size()):
		var p: Vector2 = PILLARS[i]
		var col: Color = cols[i % 3]
		var c := MeshInstance3D.new()
		var cyl := CylinderMesh.new()
		cyl.top_radius = 1.5
		cyl.bottom_radius = 1.9
		cyl.height = 5.4
		cyl.radial_segments = 16
		c.mesh = cyl
		c.material_override = body
		c.position = Vector3(p.x, 2.7, p.y)
		add_child(c)
		for y in [1.3, 3.0, 4.7]:
			var t := MeshInstance3D.new()
			var torus := TorusMesh.new()
			torus.inner_radius = 1.56 - (y - 1.3) * 0.05
			torus.outer_radius = 1.72 - (y - 1.3) * 0.05
			t.mesh = torus
			t.material_override = Fx.emissive(col, 2.4)
			t.position = Vector3(p.x, y, p.y)
			t.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(t)
		var cap := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.7
		cm.bottom_radius = 0.9
		cm.height = 0.35
		cap.mesh = cm
		cap.material_override = Fx.emissive(col, 3.0)
		cap.position = Vector3(p.x, 5.55, p.y)
		add_child(cap)
		var h: MeshInstance3D = Fx.glow(col, 7.0)
		h.position = Vector3(p.x, 5.9, p.y)
		add_child(h)
		_pulse.append({"node": h, "phase": float(i)})


func _towers() -> void:
	var body: StandardMaterial3D = Fx.metal(Color(0.11, 0.14, 0.28), 0.85, 0.32)
	for spec in [[-HALF, -HALF, MAGENTA], [HALF, -HALF, CYAN], [-HALF, HALF, CYAN], [HALF, HALF, MAGENTA]]:
		var x: float = spec[0]
		var z: float = spec[1]
		var col: Color = spec[2]
		var t := MeshInstance3D.new()
		var b := BoxMesh.new()
		b.size = Vector3(3.2, 11.0, 3.2)
		t.mesh = b
		t.material_override = body
		t.position = Vector3(x, 5.5, z)
		add_child(t)
		var beacon := MeshInstance3D.new()
		beacon.mesh = Fx.icosphere(0.9)
		beacon.material_override = Fx.emissive(col, 3.0)
		beacon.position = Vector3(x, 12.2, z)
		add_child(beacon)
		_spin.append(beacon)
		var light := OmniLight3D.new()
		light.light_color = col
		light.light_energy = 3.5
		light.omni_range = 34.0
		light.position = Vector3(x * 0.85, 9.0, z * 0.85)
		add_child(light)
		var h: MeshInstance3D = Fx.glow(col, 6.5)
		h.position = beacon.position
		add_child(h)


func _dust() -> void:
	var p := CPUParticles3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(0.14, 0.14)
	p.mesh = q
	p.material_override = Fx.additive_material(Color(0.6, 0.85, 1.0, 0.5))
	p.amount = 160
	p.lifetime = 14.0
	p.preprocess = 10.0
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = Vector3(HALF, 6.0, HALF)
	p.direction = Vector3.UP
	p.spread = 180.0
	p.initial_velocity_min = 0.1
	p.initial_velocity_max = 0.4
	p.gravity = Vector3.ZERO
	p.position = Vector3(0, 6.0, 0)
	add_child(p)


# Push a circle out of the pillars and back inside the walls. Static so any unit can call Arena.resolve().
static func resolve(pos: Vector3, radius: float) -> Vector3:
	var out: Vector3 = pos
	var lim: float = HALF - 1.4 - radius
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
