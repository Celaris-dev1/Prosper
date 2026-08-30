from flask import Flask, request, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import jwt
from functools import wraps

from config import Config
from database import init_db, create_user, get_user_by_username, get_user_by_id
from auth import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    add_to_blacklist,
    is_blacklisted,
    get_jti
)

app = Flask(__name__)
app.config.from_object(Config)

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://"
)

# Initialize database
init_db()

def validate_credentials(username: str, password: str) -> tuple[bool, str]:
    """Validate username and password against constraints."""
    if not username or not password:
        return False, "Username and password are required."
    if not (Config.MIN_USERNAME_LEN <= len(username) <= Config.MAX_USERNAME_LEN):
        return False, f"Username must be between {Config.MIN_USERNAME_LEN} and {Config.MAX_USERNAME_LEN} characters."
    if not (Config.MIN_PASSWORD_LEN <= len(password) <= Config.MAX_PASSWORD_LEN):
        return False, f"Password must be between {Config.MIN_PASSWORD_LEN} and {Config.MAX_PASSWORD_LEN} characters."
    return True, ""

def token_required(f):
    """Decorator to protect endpoints with a valid access token."""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Missing or invalid Authorization header"}), 401
        token = auth_header.split(" ")[1]
        try:
            payload = decode_token(token)
            if payload.get("type") != "access":
                return jsonify({"error": "Token is not an access token"}), 401
            if is_blacklisted(get_jti(payload)):
                return jsonify({"error": "Token has been revoked"}), 401
            user = get_user_by_id(int(payload["sub"]))
            if not user:
                return jsonify({"error": "User not found"}), 401
            request.user = user
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401
        return f(*args, **kwargs)
    return decorated

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})

@app.route("/register", methods=["POST"])
@limiter.limit(Config.RATE_LIMIT_REGISTER)
def register():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")

    valid, msg = validate_credentials(username, password)
    if not valid:
        return jsonify({"error": msg}), 400

    if get_user_by_username(username):
        return jsonify({"error": "Username already exists"}), 409

    password_hash = hash_password(password)
    user_id = create_user(username, password_hash)
    return jsonify({"id": user_id, "username": username}), 201

@app.route("/login", methods=["POST"])
@limiter.limit(Config.RATE_LIMIT_LOGIN)
def login():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")

    user = get_user_by_username(username)
    if not user or not verify_password(password, user["password_hash"]):
        return jsonify({"error": "Invalid credentials"}), 401

    access_token = create_access_token(user["id"], user["username"])
    refresh_token = create_refresh_token(user["id"], user["username"])
    return jsonify({
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "Bearer",
        "expires_in": Config.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }), 200

@app.route("/refresh", methods=["POST"])
@limiter.limit(Config.RATE_LIMIT_REFRESH)
def refresh():
    data = request.get_json(silent=True) or {}
    refresh_token = data.get("refresh_token", "")
    if not refresh_token:
        return jsonify({"error": "refresh_token is required"}), 400

    try:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            return jsonify({"error": "Token is not a refresh token"}), 401
        if is_blacklisted(get_jti(payload)):
            return jsonify({"error": "Token has been revoked"}), 401
        user = get_user_by_id(int(payload["sub"]))
        if not user:
            return jsonify({"error": "User not found"}), 401
        # Rotate refresh token (blacklist old one)
        add_to_blacklist(get_jti(payload))
        new_access = create_access_token(user["id"], user["username"])
        new_refresh = create_refresh_token(user["id"], user["username"])
        return jsonify({
            "access_token": new_access,
            "refresh_token": new_refresh,
            "token_type": "Bearer",
            "expires_in": Config.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        }), 200
    except jwt.ExpiredSignatureError:
        return jsonify({"error": "Refresh token expired"}), 401
    except jwt.InvalidTokenError:
        return jsonify({"error": "Invalid refresh token"}), 401

@app.route("/logout", methods=["POST"])
@limiter.limit(Config.RATE_LIMIT_LOGOUT)
def logout():
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return jsonify({"error": "Missing or invalid Authorization header"}), 401
    token = auth_header.split(" ")[1]
    try:
        payload = decode_token(token)
        add_to_blacklist(get_jti(payload))
        return jsonify({"message": "Successfully logged out"}), 200
    except jwt.InvalidTokenError:
        return jsonify({"error": "Invalid token"}), 401

@app.route("/me", methods=["GET"])
@token_required
def me():
    user = request.user
    return jsonify({
        "id": user["id"],
        "username": user["username"],
        "created_at": user["created_at"]
    }), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)