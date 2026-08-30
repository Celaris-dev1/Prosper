extends RefCounted

## AssetChecker: Validates individual assets (sprites, textures, etc.)
## Checks for size consistency, file formats, and metadata.

@export var sprite_size_tolerance: float = 0.1

const VALID_IMAGE_FORMATS = ["png", "jpg", "jpeg", "webp"]
const EXPECTED_SPRITE_SIZES = {
	"player": Vector2(32, 32),
	"coin": Vector2(16, 16),
	"spike": Vector2(16, 16),
	"platform": Vector2(64, 16),
	"portal": Vector2(32, 32)
}

func validate_all_assets() -> Array:
	var assets_report = []
	var project_path = ProjectSettings.get_resource_path()

	# Scan all image files in the project
	var dir = DirAccess.open(project_path)
	if dir:
		_scan_directory(dir, assets_report)
		dir.close()

	return assets_report

func validate_asset(asset_path: String) -> Dictionary:
	var result = {
		"path": asset_path,
		"valid": true,
		"errors": [],
		"warnings": [],
		"metadata": {}
	}

	# Check if file exists
	if not FileAccess.file_exists(asset_path):
		result["valid"] = false
		result["errors"].append({
			"type": "missing_file",
			"message": "Asset file does not exist",
			"severity": "high"
		})
		return result

	# Check file extension
	var ext = asset_path.get_extension().to_lower()
	if not VALID_IMAGE_FORMATS.has(ext):
		result["valid"] = false
		result["errors"].append({
			"type": "invalid_format",
			"message": "Unsupported image format: %s" % ext,
			"severity": "high"
		})
		return result

	# Load and validate image
	var image = _load_image(asset_path)
	if image == null:
		result["valid"] = false
		result["errors"].append({
			"type": "load_error",
			"message": "Failed to load image",
			"severity": "high"
		})
		return result

	# Store metadata
	result["metadata"]["size"] = Vector2(image.get_width(), image.get_height())
	result["metadata"]["format"] = ext

	# Check sprite size consistency
	_check_sprite_size(asset_path, image, result)

	return result

func _scan_directory(dir: DirAccess, report: Array) -> void:
	dir.list_dir_begin()
	var file_name = dir.get_next()
	while file_name != "":
		if dir.current_is_dir():
			if file_name != "." and file_name != "..":
				var subdir_path = dir.get_current_dir().path_join(file_name)
				var subdir = DirAccess.open(subdir_path)
				if subdir:
					_scan_directory(subdir, report)
					subdir.close()
		else:
			var ext = file_name.get_extension().to_lower()
			if VALID_IMAGE_FORMATS.has(ext):
				var full_path = dir.get_current_dir().path_join(file_name)
				report.append(validate_asset(full_path))
		file_name = dir.get_next()
	dir.list_dir_end()

func _load_image(path: String) -> Image:
	var image = Image.new()
	var error = image.load_from_file(path)
	if error != OK:
		return null
	return image

func _check_sprite_size(path: String, image: Image, result: Dictionary) -> void:
	var file_name = path.get_file().get_basename().to_lower()
	var expected_size = null

	# Find expected size based on filename patterns
	for key in EXPECTED_SPRITE_SIZES:
		if key in file_name:
			expected_size = EXPECTED_SPRITE_SIZES[key]
			break

	if expected_size == null:
		return  # No expected size for this asset type

	var actual_size = Vector2(image.get_width(), image.get_height())
	var size_diff = (actual_size - expected_size).length()

	# Calculate tolerance in pixels (10% of expected size)
	var tolerance_pixels = expected_size.length() * sprite_size_tolerance

	if size_diff > tolerance_pixels:
		result["valid"] = false
		result["errors"].append({
			"type": "size_mismatch",
			"message": "Sprite size %s doesn't match expected %s (diff: %.1fpx, tolerance: %.1fpx)" % [
				actual_size, expected_size, size_diff, tolerance_pixels
			],
			"severity": "medium"
		})