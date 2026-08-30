# state.gd
class_name ChatState
extends RefCounted

var current_channel: String = ChatConstants.CHANNEL_GLOBAL
var message_history: Array[Dictionary] = []  # {timestamp, player_id, channel, text}
var rate_limit_counts: Dictionary = {}  # player_id -> {count, reset_time}
var offline_message_queue: Dictionary = {}  # player_id -> Array[Dictionary]

func _init() -> void:
    pass

func reset_rate_limit(player_id: int) -> void:
    rate_limit_counts[player_id] = {"count": 0, "reset_time": Time.get_ticks_msec() / 1000.0 + ChatConstants.RATE_LIMIT_WINDOW_SECONDS}

func is_rate_limited(player_id: int) -> bool:
    if not rate_limit_counts.has(player_id):
        return false
    var data: Dictionary = rate_limit_counts[player_id]
    var now: float = Time.get_ticks_msec() / 1000.0
    if now >= data["reset_time"]:
        reset_rate_limit(player_id)
        return false
    return data["count"] >= ChatConstants.RATE_LIMIT_MAX_MESSAGES

func add_message(player_id: int, channel: String, text: String) -> void:
    message_history.append({
        "timestamp": Time.get_ticks_msec() / 1000.0,
        "player_id": player_id,
        "channel": channel,
        "text": text
    })
    # increment rate limit count if within window
    if rate_limit_counts.has(player_id):
        var data: Dictionary = rate_limit_counts[player_id]
        data["count"] += 1
    else:
        reset_rate_limit(player_id)
        rate_limit_counts[player_id]["count"] = 1

func queue_offline_message(player_id: int, message: Dictionary) -> void:
    if not offline_message_queue.has(player_id):
        offline_message_queue[player_id] = []
    offline_message_queue[player_id].append(message)

func get_offline_messages(player_id: int) -> Array:
    return offline_message_queue.get(player_id, [])