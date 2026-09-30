extends RefCounted
class_name Fx
# Cosmetic helpers shared by every unit: glow quads, particle bursts, shockwave rings, flat-shaded gems.

static var _glow_tex: GradientTexture2D


static func glow_texture() -> GradientTexture2D:
	if _glow_tex == null:
		var g := Gradient.new()
		g.colors = PackedColorArray([Color(1, 1, 1, 1), Color(1, 1, 1, 0.45), Color(1, 1, 1, 0)])
		g.offsets = PackedFloat32Array([0.0, 0.3, 1.0])
		var t := GradientTexture2D.new()
		t.gradient = g
		t.fill = GradientTexture2D.FILL_RADIAL
		t.fill_from = Vector2(0.5, 0.5)
		t.fill_to = Vector2(0.5, 0.0)
		t.width = 64
		t.height = 64
		_glow_tex = t
	return _glow_tex


static func additive_material(color: Color, textured: bool = true) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = color
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	if textured:
		mat.albedo_texture = glow_texture()
		mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	return mat


# A soft additive halo that always faces the camera.
static func glow(color: Color, size: float) -> MeshInstance3D:
	var q := MeshInstance3D.new()
	var m := QuadMesh.new()
	m.size = Vector2(size, size)
	q.mesh = m
	q.material_override = additive_material(color)
	q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return q


static func emissive(color: Color, energy: float = 2.0) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.emission_enabled = true
	mat.emission = color
	mat.emission_energy_multiplier = energy
	return mat


static func metal(color: Color, metallic: float = 0.8, rough: float = 0.35) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.metallic = metallic
	mat.roughness = rough
	return mat


# Flat-shaded icosahedron: the cut-gem look the drones use.
static func icosphere(radius: float) -> ArrayMesh:
	var t: float = (1.0 + sqrt(5.0)) / 2.0
	var v: Array = [Vector3(-1, t, 0), Vector3(1, t, 0), Vector3(-1, -t, 0), Vector3(1, -t, 0), Vector3(0, -1, t), Vector3(0, 1, t),
		Vector3(0, -1, -t), Vector3(0, 1, -t), Vector3(t, 0, -1), Vector3(t, 0, 1), Vector3(-t, 0, -1), Vector3(-t, 0, 1)]
	var faces: Array = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
		[3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(-1)
	for f in faces:
		st.add_vertex((v[f[0]] as Vector3).normalized() * radius)
		st.add_vertex((v[f[2]] as Vector3).normalized() * radius)
		st.add_vertex((v[f[1]] as Vector3).normalized() * radius)
	st.generate_normals()
	return st.commit()


static func burst(parent: Node, pos: Vector3, color: Color, count: int = 50, speed: float = 9.0) -> void:
	var p := CPUParticles3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(0.8, 0.8)
	p.mesh = q
	p.material_override = additive_material(color)
	p.amount = count
	p.lifetime = 0.8
	p.one_shot = true
	p.explosiveness = 1.0
	p.direction = Vector3.UP
	p.spread = 180.0
	p.initial_velocity_min = speed * 0.35
	p.initial_velocity_max = speed * 1.3
	p.gravity = Vector3(0, -14, 0)
	p.scale_amount_min = 0.5
	p.scale_amount_max = 1.2
	var fade := Gradient.new()
	fade.colors = PackedColorArray([Color(1, 1, 1, 1), Color(1, 1, 1, 0)])
	p.color_ramp = fade
	parent.add_child(p)
	p.global_position = pos
	p.emitting = true
	parent.get_tree().create_timer(1.3).timeout.connect(p.queue_free)
	ring(parent, pos, color, 5.5)


static func ring(parent: Node, pos: Vector3, color: Color, radius: float = 4.0) -> void:
	var m := MeshInstance3D.new()
	var t := TorusMesh.new()
	t.inner_radius = 0.6
	t.outer_radius = 0.85
	m.mesh = t
	var mat := additive_material(color, false)
	m.material_override = mat
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(m)
	m.global_position = Vector3(pos.x, maxf(0.08, pos.y * 0.2), pos.z)
	m.scale = Vector3(1, 0.05, 1)
	var tw: Tween = parent.create_tween()
	tw.tween_property(m, "scale", Vector3(radius, 0.05, radius), 0.45)
	tw.parallel().tween_property(mat, "albedo_color:a", 0.0, 0.45)
	tw.tween_callback(m.queue_free)


static func flash(parent: Node, pos: Vector3, color: Color, size: float = 2.4) -> void:
	var g := glow(color, size)
	parent.add_child(g)
	g.global_position = pos
	var mat: StandardMaterial3D = g.material_override as StandardMaterial3D
	var tw: Tween = parent.create_tween()
	tw.tween_property(g, "scale", Vector3.ONE * 2.0, 0.1)
	tw.parallel().tween_property(mat, "albedo_color:a", 0.0, 0.1)
	tw.tween_callback(g.queue_free)
