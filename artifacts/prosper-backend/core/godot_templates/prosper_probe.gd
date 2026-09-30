extends Node
# Pipeline-owned state report for the play gate. Registered as the ProsperProbe autoload by the
# assembler; units must not edit or replace it. A game may publish its own numbers (score, wave,
# health) by setting the root meta:  get_tree().root.set_meta("prosper_state", {"score": 12})

const INTERVAL := 0.25
const MAX_BODIES := 32

var _acc := 0.0
var _frames := 0


func _process(delta: float) -> void:
	_frames += 1
	_acc += delta
	if _acc < INTERVAL or not OS.has_feature("web"):
		return
	_acc = 0.0
	var root := get_tree().root
	var scene := get_tree().current_scene
	var bodies: Array = []
	if scene:
		_collect(scene, bodies)
	var st := {
		"frames": _frames,
		"t": snappedf(Time.get_ticks_msec() / 1000.0, 0.01),
		"fps": int(Engine.get_frames_per_second()),
		"scene": scene.scene_file_path if scene else "",
		"scene_name": str(scene.name) if scene else "",
		"bodies": bodies,
		"cam": _camera(root),
		"state": root.get_meta("prosper_state", {}),
		"uid": multiplayer.get_unique_id() if multiplayer.has_multiplayer_peer() else 1,
		"peers": Array(multiplayer.get_peers()) if multiplayer.has_multiplayer_peer() else [],
	}
	JavaScriptBridge.eval("window.__prosper=" + JSON.stringify(st) + ";")


func _collect(n: Node, out: Array) -> void:
	if out.size() >= MAX_BODIES:
		return
	if n is CharacterBody3D or n is RigidBody3D or n is VehicleBody3D:
		var p: Vector3 = n.global_position
		out.append({"n": str(n.name), "p": [snappedf(p.x, 0.01), snappedf(p.y, 0.01), snappedf(p.z, 0.01)]})
	elif n is CharacterBody2D or n is RigidBody2D:
		var q: Vector2 = n.global_position
		out.append({"n": str(n.name), "p": [snappedf(q.x, 0.01), snappedf(q.y, 0.01), 0.0]})
	for c in n.get_children():
		_collect(c, out)


func _camera(root: Window) -> Array:
	var cam := root.get_camera_3d()
	if cam == null:
		return []
	var p := cam.global_position
	var r := cam.global_rotation
	return [snappedf(p.x, 0.01), snappedf(p.y, 0.01), snappedf(p.z, 0.01),
			snappedf(r.x, 0.01), snappedf(r.y, 0.01), snappedf(r.z, 0.01)]
