from flask import Flask, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from routes import bp as auth_bp
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://"
)

# Apply rate limits to specific endpoints
limiter.limit(Config.RATE_LIMIT_LOGIN)(auth_bp.views["login"])
limiter.limit(Config.RATE_LIMIT_REGISTER)(auth_bp.views["register"])
limiter.limit(Config.RATE_LIMIT_REFRESH)(auth_bp.views["refresh"])
limiter.limit(Config.RATE_LIMIT_LOGOUT)(auth_bp.views["logout"])

app.register_blueprint(auth_bp, url_prefix="/auth")

@app.errorhandler(400)
def bad_request(e):
    return jsonify({"error": str(e.description)}), 400

@app.errorhandler(401)
def unauthorized(e):
    return jsonify({"error": str(e.description)}), 401

@app.errorhandler(429)
def ratelimit_handler(e):
    return jsonify({"error": "Rate limit exceeded"}), 429

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)