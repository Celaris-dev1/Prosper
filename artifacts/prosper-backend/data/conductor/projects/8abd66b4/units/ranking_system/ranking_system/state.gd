extends RefCounted
class_name RankingState

# Current season ID (increments each rollover)
var current_season: int = 1
# Cache of player ratings: { player_id: { season: rating } }
var rating_cache: Dictionary = {}
# Cache of match results processed: { match_id: true } to prevent duplicate processing
var processed_matches: Dictionary = {}
# Cache of last match timestamp per player: { player_id: unix_time }
var last_match_time: Dictionary = {}

func reset() -> void:
    current_season = 1
    rating_cache.clear()
    processed_matches.clear()
    last_match_time.clear()