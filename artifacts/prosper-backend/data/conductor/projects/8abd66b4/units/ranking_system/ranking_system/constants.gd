extends RefCounted
class_name RankingConstants

# ELO Parameters
const ELO_INITIAL := 1200.0
const K_FACTOR_NORMAL := 32.0
const K_FACTOR_PLACEMENT := 64.0
const PLACEMENT_MATCHES := 10
const MAX_RATING_CHANGE := 50.0
const MIN_RATING := 100.0
const MAX_RATING := 3000.0

# Decay
const DECAY_DAYS := 30
const DECAY_RATE := 20.0

# Season
const SEASON_LENGTH_DAYS := 90

# Disconnect handling
const DISCONNECT_THRESHOLD_SECONDS := 30
const DISCONNECT_LOSS_PENALTY := 1.5

# Anti-farming: minimum time between match results for same player
const MIN_MATCH_INTERVAL_SECONDS := 60