extends RefCounted

## DesignValidator: Central orchestrator for design validation.
## Validates scenes, assets, and generates a design report.

const AssetChecker := preload("res://tools/asset_checker.gd")
const SceneChecker := preload("res://tools/scene_checker.gd")

@export var sprite_size_tolerance: float = 0.1  # 10% size tolerance
@export var collision_margin: float = 0.05      # 5% margin for collision shapes
@export var animation_fps_tolerance: float = 1.0 # ±1 FPS tolerance

var report: Dictionary = {
	"timestamp": "",
	"scenes": [],
	"assets": [],
	"errors": [],
	"warnings": [],
	"summary": {}
}

func validate_project() -> Dictionary:
	var start_time = Time.get_unix_time_from_system()
	report["timestamp"] = Time.get_datetime_dict_from_unix_time(start_time)

	# Validate all scenes
	var scene_checker = SceneChecker.new()
	scene_checker.sprite_size_tolerance = sprite_size_tolerance
	scene_checker.collision_margin = collision_margin
	scene_checker.animation_fps_tolerance = animation_fps_tolerance
	report["scenes"] = scene_checker.validate_all_scenes()

	# Validate all assets
	var asset_checker = AssetChecker.new()
	asset_checker.sprite_size_tolerance = sprite_size_tolerance
	report["assets"] = asset_checker.validate_all_assets()

	# Generate summary
	generate_summary()

	return report

func validate_scene(scene_path: String) -> Dictionary:
	var scene_checker = SceneChecker.new()
	scene_checker.sprite_size_tolerance = sprite_size_tolerance
	scene_checker.collision_margin = collision_margin
	scene_checker.animation_fps_tolerance = animation_fps_tolerance
	return scene_checker.validate_scene(scene_path)

func validate_asset(asset_path: String) -> Dictionary:
	var checker = AssetChecker.new()
	checker.sprite_size_tolerance = sprite_size_tolerance
	return checker.validate_asset(asset_path)

func generate_summary() -> void:
	var total_errors = report["errors"].size()
	var total_warnings = report["warnings"].size()
	var total_scenes = report["scenes"].size()
	var total_assets = report["assets"].size()

	report["summary"] = {
		"total_scenes": total_scenes,
		"total_assets": total_assets,
		"total_errors": total_errors,
		"total_warnings": total_warnings,
		"validation_status": "PASS" if total_errors == 0 else "FAIL"
	}

func save_report_to_file(file_path: String) -> void:
	var file = FileAccess.open(file_path, FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(report, "\t"))
		file.close()
	else:
		report["errors"].append({
			"type": "file_error",
			"message": "Failed to save report to %s" % file_path,
			"severity": "high"
		})