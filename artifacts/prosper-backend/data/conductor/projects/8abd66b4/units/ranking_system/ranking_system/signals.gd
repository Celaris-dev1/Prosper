extends RefCounted
class_name RankingSignals

signal rating_updated(player_id: String, season: int, new_rating: float, change: float)
signal season_rolled_over(previous_season: int, new_season: int)
signal leaderboard_updated(season: int, top_players: Array)
signal error_occurred(error_code: String, details: Dictionary)