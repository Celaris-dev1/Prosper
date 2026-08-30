import sqlite3
import re
from flask import Blueprint, request, jsonify
from werkzeug.exceptions import BadRequest, Unauthorized
from auth import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    blacklist_token,
    is_token_blacklisted
)
from config import Config

bp = Blueprint("auth", __name__)

def get_db():
    """Get a SQLite connection and ensure schema exists."""
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    return conn

def validate_email(email: str) -> bool:
    return re.match(Config.EMAIL_REGEX, email) is not None

def validate_password(password: str) -> bool:
    return len(password) >= Config.PASSWORD_MIN_LENGTH

@bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        raise BadRequest("Email and password are required")
    if not validate_email(email):
        raise BadRequest("Invalid email format")
    if not validate_password(password):
        raise BadRequest(f"Password must be at least {Config.PASSWORD_MIN_LENGTH} characters")

    conn = get_db()
    try:
        # Check if user exists
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            raise BadRequest("Email already registered")

        password_hash = hash_password(password)
        cur = conn.execute(
            "INSERT INTO users (email, password_hash) VALUES (?, ?)",
            (email, password_hash)
        )
        conn.commit()
        user_id = cur.lastrowid
        return jsonify({"message": "User created", "user_id": user_id}), 201
    except sqlite3.IntegrityError:
        raise BadRequest("Email already registered")
    finally:
        conn.close()

@bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        raise BadRequest("Email and password are required")

    conn = get_db()
    try:
        user = conn.execute(
            "SELECT id, password_hash FROM users WHERE email = ?", (email,)
        ).fetchone()
        if not user or not verify_password(password, user["password_hash"]):
            raise Unauthorized("Invalid credentials")

        access_token = create_access_token(user["id"])
        refresh_token = create_refresh_token(user["id"])
        return jsonify({
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "Bearer",
            "expires_in": Config.ACCESS_TOKEN_EXPIRY
        }), 200
    finally:
        conn.close()

@bp.post("/refresh")
def refresh():
    data = request.get_json(silent=True) or {}
    refresh_token = data.get("refresh_token", "")

    if not refresh_token:
        raise BadRequest("refresh_token is required")

    try:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise Unauthorized("Invalid token type")
        if is_token_blacklisted(refresh_token):
            raise Unauthorized("Token has been revoked")
        user_id = int(payload["sub"])
        access_token = create_access_token(user_id)
        return jsonify({
            "access_token": access_token,
            "token_type": "Bearer",
            "expires_in": Config.ACCESS_TOKEN_EXPIRY
        }), 200
    except jwt.PyJWTError:
        raise Unauthorized("Invalid or expired refresh token")

@bp.post("/logout")
def logout():
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise Unauthorized("Missing bearer token")
    access_token = auth_header.split(" ", 1)[1]

    data = request.get_json(silent=True) or {}
    refresh_token = data.get("refresh_token", "")

    # Blacklist both tokens if valid
    if access_token:
        blacklist_token(access_token)
    if refresh_token:
        blacklist_token(refresh_token)

    return jsonify({"message": "Logged out"}), 200