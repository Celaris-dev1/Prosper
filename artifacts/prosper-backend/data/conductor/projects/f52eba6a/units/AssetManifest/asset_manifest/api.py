import os
import time
import secrets
from functools import wraps
from flask import Flask, request, jsonify, abort
from .models import Asset, Manifest
from .storage import load_manifest, save_manifest

app = Flask(__name__)

# Configuration
MANIFEST_FILE = os.environ.get("ASSET_MANIFEST_FILE", "manifest.json")
API_KEY = os.environ.get("ASSET_MANIFEST_API_KEY")
if not API_KEY:
    API_KEY = secrets.token_hex(32)
    print("Warning: ASSET_MANIFEST_API_KEY not set, using generated key. Set it for stable access.")
RATE_LIMIT = 100  # requests per minute
RATE_LIMIT_WINDOW = 60  # seconds

# In-memory rate limit store: {ip: [timestamps]}
_rate_store = {}

# Load manifest at startup
manifest = load_manifest(MANIFEST_FILE)

def save_manifest_to_disk():
    save_manifest(manifest, MANIFEST_FILE)

def require_api_key(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        key = request.headers.get("X-API-Key")
        if not key or key != API_KEY:
            abort(401, description="Invalid or missing API key")
        return f(*args, **kwargs)
    return decorated

def rate_limit(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        ip = request.remote_addr or "unknown"
        now = time.time()
        if ip in _rate_store:
            _rate_store[ip] = [t for t in _rate_store[ip] if now - t < RATE_LIMIT_WINDOW]
        else:
            _rate_store[ip] = []
        if len(_rate_store[ip]) >= RATE_LIMIT:
            abort(429, description="Rate limit exceeded")
        _rate_store[ip].append(now)
        return f(*args, **kwargs)
    return decorated

@app.errorhandler(400)
def bad_request(e):
    return jsonify({"error": "Bad request", "message": str(e)}), 400

@app.errorhandler(401)
def unauthorized(e):
    return jsonify({"error": "Unauthorized", "message": str(e)}), 401

@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Not found", "message": str(e)}), 404

@app.errorhandler(429)
def too_many_requests(e):
    return jsonify({"error": "Too many requests", "message": str(e)}), 429

@app.errorhandler(500)
def internal_error(e):
    return jsonify({"error": "Internal server error", "message": "An unexpected error occurred"}), 500

@app.route("/health", methods=["GET"])
@require_api_key
@rate_limit
def health():
    return jsonify({"status": "ok"})

@app.route("/api/assets", methods=["GET"])
@require_api_key
@rate_limit
def list_assets():
    asset_type = request.args.get("type")
    assets = manifest.list_assets(asset_type)
    return jsonify({"assets": [a.to_dict() for a in assets]})

@app.route("/api/assets/<asset_id>", methods=["GET"])
@require_api_key
@rate_limit
def get_asset(asset_id):
    asset = manifest.get_asset(asset_id)
    if not asset:
        abort(404, description=f"Asset {asset_id} not found")
    return jsonify(asset.to_dict())

@app.route("/api/assets", methods=["POST"])
@require_api_key
@rate_limit
def create_asset():
    data = request.get_json(silent=True)
    if not data:
        abort(400, description="Invalid JSON body")
    try:
        asset = Asset.from_dict(data)
        manifest.add_asset(asset)
        save_manifest_to_disk()
        return jsonify(asset.to_dict()), 201
    except ValueError as e:
        abort(400, description=str(e))

@app.route("/api/assets/<asset_id>", methods=["PUT"])
@require_api_key
@rate_limit
def update_asset(asset_id):
    data = request.get_json(silent=True)
    if not data:
        abort(400, description="Invalid JSON body")
    if "id" in data and data["id"] != asset_id:
        abort(400, description="Asset id in body does not match URL")
    data["id"] = asset_id
    try:
        asset = Asset.from_dict(data)
        manifest.update_asset(asset)
        save_manifest_to_disk()
        return jsonify(asset.to_dict())
    except KeyError as e:
        abort(404, description=str(e))
    except ValueError as e:
        abort(400, description=str(e))

@app.route("/api/assets/<asset_id>", methods=["DELETE"])
@require_api_key
@rate_limit
def delete_asset(asset_id):
    try:
        manifest.remove_asset(asset_id)
        save_manifest_to_disk()
        return "", 204
    except KeyError as e:
        abort(404, description=str(e))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)