extends Node
class_name ScoreManager

signal score_changed(new_score: int)
signal score_overflow
signal invalid_score_operation

@export var score_data_path: String = constants.SCORE_DATA_PATH
var _score: int = constants.DEFAULT_SCORE
var _config: Dictionary = {}

func _ready() -> void:
    load_configuration()
    _score = _config.get("default_score", constants.DEFAULT_SCORE)

func load_configuration() -> void:
    var file = FileAccess.open(score_data_path, FileAccess.READ)
    if file:
        var json = JSON.new()
        var parse_result = json.parse(file.get_as_text())
        if parse_result == OK:
            _config = json.get_data()
        else:
            push_error("Failed to parse score configuration: %s" % json.get_error_message())
            _config = {
                "default_score": constants.DEFAULT_SCORE,
                "max_score": constants.MAX_SCORE,
                "min_score": constants.MIN_SCORE,
                "point_values": {
                    "enemy_kill": constants.ENEMY_KILL_POINTS,
                    "pickup_collect": constants.PICKUP_COLLECT_POINTS,
                    "boss_defeat": constants.BOSS_DEFEAT_POINTS
                }
            }
        file.close()
    else:
        push_error("Score configuration file not found: %s" % score_data_path)
        _config = {
            "default_score": constants.DEFAULT_SCORE,
            "max_score": constants.MAX_SCORE,
            "min_score": constants.MIN_SCORE,
            "point_values": {
                "enemy_kill": constants.ENEMY_KILL_POINTS,
                "pickup_collect": constants.PICKUP_COLLECT_POINTS,
                "boss_defeat": constants.BOSS_DEFEAT_POINTS
            }
        }

func get_score() -> int:
    return _score

func add_points(points: int, source: String = "") -> bool:
    if points <= 0:
        push_error("Invalid points value: %d" % points)
        emit_signal("invalid_score_operation")
        return false

    var max_score = _config.get("max_score", constants.MAX_SCORE)
    var new_score = _score + points

    if new_score > max_score:
        push_error("Score overflow detected: %d + %d = %d (max: %d)" % [_score, points, new_score, max_score])
        emit_signal("score_overflow")
        _score = max_score
        emit_signal("score_changed", _score)
        return false

    _score = new_score
    emit_signal("score_changed", _score)
    return true

func reset_score() -> void:
    _score = _config.get("default_score", constants.DEFAULT_SCORE)
    emit_signal("score_changed", _score)

func get_point_value(point_type: String) -> int:
    var point_values = _config.get("point_values", {})
    return point_values.get(point_type, 0)