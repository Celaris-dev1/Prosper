extends Node
class_name RankingSystem

# Dependencies (injected, not directly instantiated to allow mocking)
var persistence: RefCounted  # Should implement methods: get_player_rating, update_player_rating, get_season_info, record_match_result, get_leaderboard
var signals: RankingSignals = RankingSignals.new()
var state: RankingState = RankingState.new()

func _init(persistence_layer: RefCounted) -> void:
    persistence = persistence_layer
    _load_season_info()

func _load_season_info() -> void:
    # Fetch current season from persistence
    var season_info = persistence.get_season_info()
    if season_info:
        state.current_season = season_info.season
    else:
        state.current_season = 1

# Public API: Process a completed match result
func process_match_result(match_data: Dictionary) -> bool:
    # Validate input
    if not _validate_match_data(match_data):
        signals.error_occurred.emit("invalid_match_data", match_data)
        return false
    
    var match_id: String = match_data.get("match_id", "")
    if state.processed_matches.has(match_id):
        signals.error_occurred.emit("duplicate_match", {"match_id": match_id})
        return false
    
    # Check anti-farming: each player must not have a match within MIN_MATCH_INTERVAL
    var current_time = Time.get_unix_time_from_system()
    for player in match_data.get("players", []):
        var pid: String = player.get("player_id", "")
        if state.last_match_time.has(pid) and (current_time - state.last_match_time[pid]) < RankingConstants.MIN_MATCH_INTERVAL_SECONDS:
            signals.error_occurred.emit("too_frequent_match", {"player_id": pid})
            return false
    
    # Validate match integrity with world_server (simplified: we trust the signed token)
    if not _verify_match_token(match_data.get("token", "")):
        signals.error_occurred.emit("invalid_token", {"match_id": match_id})
        return false
    
    # Mark as processed
    state.processed_matches[match_id] = true
    for player in match_data.get("players", []):
        var pid: String = player.get("player_id", "")
        state.last_match_time[pid] = current_time
    
    # Handle disconnects (players who left early)
    var disconnect_players = _get_disconnected_players(match_data)
    
    # Calculate new ratings
    var results = _calculate_ratings(match_data, disconnect_players)
    
    # Persist updates
    for result in results:
        var player_id: String = result["player_id"]
        var season: int = state.current_season
        var old_rating: float = _get_player_rating(player_id, season)
        var new_rating: float = result["new_rating"]
        var change: float = new_rating - old_rating
        persistence.update_player_rating(player_id, season, new_rating, result["matches_played"], result["wins"], result["losses"])
        signals.rating_updated.emit(player_id, season, new_rating, change)
    
    # Check for season rollover
    _check_season_rollover()
    
    return true

# Public API: Get leaderboard
func get_leaderboard(season: int = -1, limit: int = 100) -> Array:
    if season == -1:
        season = state.current_season
    # Rate limit: simple check on last query time (not implemented here for brevity)
    var leaderboard = persistence.get_leaderboard(season, limit)
    signals.leaderboard_updated.emit(season, leaderboard)
    return leaderboard

# Public API: Get player rating
func get_player_rating(player_id: String, season: int = -1) -> float:
    if season == -1:
        season = state.current_season
    return _get_player_rating(player_id, season)

# Internal: fetch rating from cache or persistence
func _get_player_rating(player_id: String, season: int) -> float:
    if state.rating_cache.has(player_id) and state.rating_cache[player_id].has(season):
        return state.rating_cache[player_id][season]
    var rating = persistence.get_player_rating(player_id, season)
    if rating == null:
        rating = RankingConstants.ELO_INITIAL
    if not state.rating_cache.has(player_id):
        state.rating_cache[player_id] = {}
    state.rating_cache[player_id][season] = rating
    return rating

# Internal: Validate match data structure
func _validate_match_data(match_data: Dictionary) -> bool:
    if not match_data.has("match_id") or not match_data.has("players"):
        return false
    var players = match_data["players"]
    if not players is Array or players.size() < 2:
        return false
    for p in players:
        if not p.has("player_id") or not p.has("team") or not p.has("score"):
            return false
        if not p["team"] is int or not p["score"] is float:
            return false
    # Check for duplicate player IDs
    var seen = {}
    for p in players:
        if seen.has(p["player_id"]):
            return false
        seen[p["player_id"]] = true
    return true

# Internal: Verify match token (simplified; real implementation would use HMAC)
func _verify_match_token(token: String) -> bool:
    # In production, verify against world_server's public key or shared secret.
    # For now, accept any non-empty token.
    return token.length() > 0

# Internal: Identify players who disconnected early
func _get_disconnected_players(match_data: Dictionary) -> Dictionary:
    var disconnect_map = {}
    for p in match_data.get("players", []):
        if p.has("disconnected") and p["disconnected"]:
            disconnect_map[p["player_id"]] = true
    return disconnect_map

# Internal: ELO calculation
func _calculate_ratings(match_data: Dictionary, disconnect_players: Dictionary) -> Array:
    var players = match_data["players"]
    var n = players.size()
    var results = []
    
    # Build player list with current ratings
    var player_ratings = {}
    var player_teams = {}
    var player_scores = {}
    for p in players:
        var pid = p["player_id"]
        player_ratings[pid] = _get_player_rating(pid, state.current_season)
        player_teams[pid] = p["team"]
        player_scores[pid] = p["score"]
    
    # Determine outcome: For each player, compute expected score vs each opponent
    for p in players:
        var pid = p["player_id"]
        var rating = player_ratings[pid]
        var expected_sum = 0.0
        for opp in players:
            var oid = opp["player_id"]
            if oid == pid:
                continue
            # Ties: score = 0.5, win = 1.0, loss = 0.0
            var actual_score = 0.0
            if player_scores[pid] > player_scores[oid]:
                actual_score = 1.0
            elif player_scores[pid] == player_scores[oid]:
                actual_score = 0.5
            else:
                actual_score = 0.0
            # Disconnect penalty: if opponent disconnected, treat as win for this player
            if disconnect_players.has(oid):
                actual_score = 1.0
            # If this player disconnected, treat as loss (already handled by actual_score)
            # Compute expected score using ELO formula
            var expected = 1.0 / (1.0 + pow(10.0, (player_ratings[oid] - rating) / 400.0))
            expected_sum += expected
        # Average expected score across opponents
        expected_avg = expected_sum / (n - 1)
        # Determine K-factor
        var matches_played = persistence.get_player_matches_played(pid, state.current_season)
        var k = RankingConstants.K_FACTOR_PLACEMENT if matches_played < RankingConstants.PLACEMENT_MATCHES else RankingConstants.K_FACTOR_NORMAL
        # Disconnect penalty: if this player disconnected, multiply K by penalty
        if disconnect_players.has(pid):
            k *= RankingConstants.DISCONNECT_LOSS_PENALTY
        # Compute actual score against all opponents (average)
        actual_sum = 0.0
        for opp in players:
            var oid = opp["player_id"]
            if oid == pid:
                continue
            var actual = 0.0
            if player_scores[pid] > player_scores[oid]:
                actual = 1.0
            elif player_scores[pid] == player_scores[oid]:
                actual = 0.5
            else:
                actual = 0.0
            if disconnect_players.has(oid):
                actual = 1.0
            actual_sum += actual
        actual_avg = actual_sum / (n - 1)
        
        var delta = k * (actual_avg - expected_avg)
        # Clamp delta to MAX_RATING_CHANGE
        delta = clamp(delta, -RankingConstants.MAX_RATING_CHANGE, RankingConstants.MAX_RATING_CHANGE)
        var new_rating = clamp(rating + delta, RankingConstants.MIN_RATING, RankingConstants.MAX_RATING)
        # Update matches played, wins, losses
        var wins = 0
        var losses = 0
        for opp in players:
            var oid = opp["player_id"]
            if oid == pid:
                continue
            if player_scores[pid] > player_scores[oid]:
                wins += 1
            elif player_scores[pid] < player_scores[oid]:
                losses += 1
        results.append({
            "player_id": pid,
            "new_rating": new_rating,
            "matches_played": matches_played + 1,
            "wins": wins,
            "losses": losses
        })
    return results

# Internal: Check season rollover
func _check_season_rollover() -> void:
    var season_info = persistence.get_season_info()
    if season_info and season_info.has("season_end") and Time.get_unix_time_from_system() > season_info["season_end"]:
        var old_season = state.current_season
        var new_season = old_season + 1
        persistence.rollover_season(old_season, new_season)
        state.current_season = new_season
        state.rating_cache.clear()  # Clear cache for new season
        signals.season_rolled_over.emit(old_season, new_season)
        # Optionally apply decay to old season ratings? Usually reset or carry over with decay.
        # We'll apply decay to old ratings before resetting (not implemented here for brevity)