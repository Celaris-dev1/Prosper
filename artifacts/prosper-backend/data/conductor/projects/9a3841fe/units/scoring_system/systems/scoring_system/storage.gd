extends RefCounted
class_name ScoreStorage

const SAVE_PATH := "user://scores.json"
const MAX_SCORES := 10

var high_scores: Array[Dictionary] = []

func _init() -> void:
    load_scores()

func save_score(name: String, score: int) -> void:
    if name.is_empty() or score < 0:
        return

    var new_entry = {"name": name, "score": score, "timestamp": Time.get_unix_time_from_system()}
    high_scores.append(new_entry)
    high_scores.sort_custom(_sort_scores)
    if high_scores.size() > MAX_SCORES:
        high_scores.resize(MAX_SCORES)
    _save_to_disk()

func get_high_scores() -> Array[Dictionary]:
    return high_scores.duplicate()

func load_scores() -> void:
    var file = FileAccess.open(SAVE_PATH, FileAccess.READ)
    if file:
        var json = JSON.new()
        var parse_result = json.parse(file.get_as_text())
        if parse_result == OK:
            high_scores = json.get_data()
        file.close()

func _save_to_disk() -> void:
    var file = FileAccess.open(SAVE_PATH, FileAccess.WRITE)
    if file:
        var json = JSON.new()
        json.stringify(high_scores)
        file.store_string(json.get_string())
        file.close()

func _sort_scores(a: Dictionary, b: Dictionary) -> bool:
    return a["score"] > b["score"]

func clear_scores() -> void:
    high_scores.clear()
    _save_to_disk()