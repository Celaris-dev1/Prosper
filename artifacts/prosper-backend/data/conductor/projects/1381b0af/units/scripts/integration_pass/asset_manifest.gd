extends RefCounted
class_name AssetManifest

var assets: Dictionary = {}

func register_asset(id: String, path: String) -> void:
    assets[id] = path

func get_asset_path(id: String) -> String:
    return assets.get(id, "")