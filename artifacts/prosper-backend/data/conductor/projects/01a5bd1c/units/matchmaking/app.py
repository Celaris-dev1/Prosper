import os
import time
from functools import wraps
from flask import Flask, request, jsonify, g
from matchmaking_service import MatchmakingService

app = Flask(__name__)

# Configuration
API_TOKEN = os.environ.get("MATCHMAKING_API_TOKEN")
if not API_TOKEN:
    raise RuntimeError("MATCHMAKING_API_TOKEN environment variable must be set")

# Rate limiting configuration
RATE_LIMIT_REQUESTS = 10  # per minute
RATE_LIMIT_WINDOW = 60  # seconds

# In-memory rate limit store: IP -> list of timestamps
_rate_limit_store = {}

# Initialize matchmaking service
matchmaking_service = MatchmakingService()

def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get("Authorization")
        if not token or token != f"Bearer {API_TOKEN}":
            return jsonify({"error": "Unauthorized"}), 401
        return f(*args, **kwargs)
    return decorated

def rate_limit(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        ip = request.remote_addr or "unknown"
        now = time.time()
        # Clean old timestamps
        _rate_limit_store[ip] = [t for t in _rate_limit_store.get(ip, []) if now - t < RATE_LIMIT_WINDOW]
        if len(_rate_limit_store[ip]) >= RATE_LIMIT_REQUESTS:
            return jsonify({"error": "Rate limit exceeded"}), 429
        _rate_limit_store[ip].append(now)
        return f(*args, **kwargs)
    return decorated

def validate_join_payload(data):
    """Validate the join request payload. Returns (is_valid, error_message)."""
    if not data:
        return False, "Request body must be JSON"
    player_id = data.get("player_id")
    faction = data.get("faction")
    level = data.get("level")
    if not isinstance(player_id, str) or not player_id.strip():
        return False, "player_id must be a non-empty string"
    if faction not in ("red", "blue"):
        return False, "faction must be 'red' or 'blue'"
    if not isinstance(level, int) or not 1 <= level <= 100:
        return False, "level must be an integer between 1 and 100"
    return True, ""

@app.route("/matchmaking/join", methods=["POST"])
@require_auth
@rate_limit
def join():
    data = request.get_json(silent=True)
    valid, error = validate_join_payload(data)
    if not valid:
        return jsonify({"error": error}), 400
    try:
        result = matchmaking_service.join(data["player_id"], data["faction"], data["level"])
        return jsonify(result), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 503

@app.route("/matchmaking/status/<request_id>", methods=["GET"])
@require_auth
@rate_limit
def status(request_id):
    result = matchmaking_service.status(request_id)
    if result is None:
        return jsonify({"error": "Request not found"}), 404
    return jsonify(result), 200

@app.route("/matchmaking/cancel/<request_id>", methods=["POST"])
@require_auth
@rate_limit
def cancel(request_id):
    success = matchmaking_service.cancel(request_id)
    if not success:
        return jsonify({"error": "Request not found or already cancelled"}), 404
    return jsonify({"status": "cancelled"}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)