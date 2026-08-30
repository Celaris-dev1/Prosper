import re
from datetime import datetime, timezone
from flask import Flask, request, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_jwt_extended import (
    JWTManager, jwt_required, get_jwt, get_jwt_identity,
    create_access_token, create_refresh_token, jwt_refresh_token_required
)
from sqlalchemy.exc import IntegrityError

from config import Config
from models import db, User, TokenBlacklist
from auth import bcrypt, hash_password, verify_password, generate_tokens, blacklist_token, is_token_blacklisted

app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)
bcrypt.init_app(app)
jwt = JWTManager(app)
limiter = Limiter(app, key_func=get_remote_address, default_limits=["200 per day"])

# Create tables
with app.app_context():
    db.create_all()

# JWT blacklist loader
@jwt.token_in_blocklist_loader
def check_if_token_revoked(jwt_header, jwt_payload):
    jti = jwt_payload["jti"]
    return is_token_blacklisted(jti)

# Helper validation functions
def validate_username(username):
    if not username or not isinstance(username, str):
        return False
    if not re.match(r"^[a-zA-Z0-9_]{3,50}$", username):
        return False
    return True

def validate_password(password):
    if not password or not isinstance(password, str):
        return False
    if len(password) < 8:
        return False
    return True

def validate_email(email):
    if email is None:
        return True  # optional
    if not isinstance(email, str) or not re.match(r"^[^@]+@[^@]+\.[^@]+$", email):
        return False
    return True

# Routes
@app.route("/register", methods=["POST"])
@limiter.limit(Config.RATE_LIMITS["register"])
def register():
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    password = data.get("password")
    email = data.get("email")

    if not validate_username(username):
        return jsonify({"msg": "Invalid username. Must be 3-50 alphanumeric/underscore characters."}), 400
    if not validate_password(password):
        return jsonify({"msg": "Password must be at least 8 characters."}), 400
    if not validate_email(email):
        return jsonify({"msg": "Invalid email format."}), 400

    user = User(username=username, email=email, password_hash=hash_password(password))
    try:
        db.session.add(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"msg": "Username or email already exists."}), 409

    access_token, refresh_token = generate_tokens(user)
    return jsonify({
        "access_token": access_token,
        "refresh_token": refresh_token,
        "user": user.to_dict()
    }), 201

@app.route("/login", methods=["POST"])
@limiter.limit(Config.RATE_LIMITS["login"])
def login():
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({"msg": "Username and password required."}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not verify_password(password, user.password_hash):
        return jsonify({"msg": "Invalid credentials."}), 401

    access_token, refresh_token = generate_tokens(user)
    return jsonify({
        "access_token": access_token,
        "refresh_token": refresh_token,
        "user": user.to_dict()
    }), 200

@app.route("/refresh", methods=["POST"])
@limiter.limit(Config.RATE_LIMITS["refresh"])
@jwt_refresh_token_required
def refresh():
    current_user_id = get_jwt_identity()
    user = User.query.get(int(current_user_id))
    if not user:
        return jsonify({"msg": "User not found."}), 404

    new_access_token = create_access_token(identity=str(user.id), additional_claims={"username": user.username})
    return jsonify({"access_token": new_access_token}), 200

@app.route("/logout", methods=["POST"])
@limiter.limit(Config.RATE_LIMITS["logout"])
@jwt_required()
def logout():
    # Blacklist the current access token
    jwt_data = get_jwt()
    jti = jwt_data["jti"]
    token_type = jwt_data["type"]
    expires_at = datetime.fromtimestamp(jwt_data["exp"], tz=timezone.utc)
    blacklist_token(jti, token_type, expires_at)

    # Optionally blacklist a provided refresh token
    data = request.get_json(silent=True) or {}
    refresh_token = data.get("refresh_token")
    if refresh_token:
        try:
            # Decode refresh token to get its jti and expiry
            from flask_jwt_extended import decode_token
            decoded = decode_token(refresh_token)
            blacklist_token(decoded["jti"], decoded["type"], datetime.fromtimestamp(decoded["exp"], tz=timezone.utc))
        except Exception:
            pass  # Invalid refresh token, ignore

    return jsonify({"msg": "Successfully logged out."}), 200

@app.route("/me", methods=["GET"])
@jwt_required()
def me():
    user_id = get_jwt_identity()
    user = User.query.get(int(user_id))
    if not user:
        return jsonify({"msg": "User not found."}), 404
    return jsonify(user.to_dict()), 200

@app.errorhandler(429)
def ratelimit_handler(e):
    return jsonify({"msg": "Rate limit exceeded. Please try again later."}), 429

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)