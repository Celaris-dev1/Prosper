from flask import Blueprint, request, jsonify
from werkzeug.security import check_password_hash
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from models import User, db
from utils import generate_token, validate_token, blacklist_token, is_token_blacklisted
from datetime import datetime, timedelta

auth_bp = Blueprint('auth', __name__)
limiter = Limiter(get_remote_address)

@auth_bp.route('/register', methods=['POST'])
@limiter.limit("5 per minute")
def register():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid request"}), 400

    email = data.get('email')
    password = data.get('password')
    if not email or not password:
        return jsonify({"error": "Email and password required"}), 400

    # Validate email format (simple)
    if '@' not in email:
        return jsonify({"error": "Invalid email"}), 400

    # Check if user exists
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 409

    # Create user (password hashing done in model)
    user = User(email=email)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return jsonify({"message": "User created"}), 201

@auth_bp.route('/login', methods=['POST'])
@limiter.limit("10 per minute")
def login():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid request"}), 400

    email = data.get('email')
    password = data.get('password')
    if not email or not password:
        return jsonify({"error": "Email and password required"}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid credentials"}), 401

    # Generate tokens
    access_token = generate_token(user.id, 'access', expires_delta=timedelta(seconds=current_app.config['JWT_EXPIRATION']))
    refresh_token = generate_token(user.id, 'refresh', expires_delta=timedelta(seconds=current_app.config['JWT_REFRESH_EXPIRATION']))

    return jsonify({
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "Bearer"
    }), 200

@auth_bp.route('/refresh', methods=['POST'])
@limiter.limit("10 per minute")
def refresh():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid request"}), 400

    refresh_token = data.get('refresh_token')
    if not refresh_token:
        return jsonify({"error": "Refresh token required"}), 400

    # Validate refresh token
    payload = validate_token(refresh_token, token_type='refresh')
    if not payload:
        return jsonify({"error": "Invalid or expired refresh token"}), 401

    # Check blacklist
    if is_token_blacklisted(refresh_token):
        return jsonify({"error": "Token has been revoked"}), 401

    user_id = payload['sub']
    new_access_token = generate_token(user_id, 'access', expires_delta=timedelta(seconds=current_app.config['JWT_EXPIRATION']))
    return jsonify({"access_token": new_access_token, "token_type": "Bearer"}), 200

@auth_bp.route('/logout', methods=['POST'])
@limiter.limit("10 per minute")
def logout():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid request"}), 400

    token = data.get('access_token')
    if not token:
        return jsonify({"error": "Access token required"}), 400

    # Validate token (even if expired, we want to blacklist it)
    payload = validate_token(token, token_type='access', verify_exp=False)
    if not payload:
        return jsonify({"error": "Invalid token"}), 401

    # Blacklist the token
    blacklist_token(token, payload['exp'])
    return jsonify({"message": "Logged out"}), 200