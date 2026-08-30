from flask import Blueprint, request, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from .database import db, User, BlacklistedToken
from .auth import hash_password, verify_password, create_access_token, create_refresh_token, decode_token, blacklist_token, is_token_blacklisted, TokenError
from .config import Config
from datetime import datetime, timezone
import re

auth_bp = Blueprint('auth', __name__)
limiter = Limiter(key_func=get_remote_address)

# Validation helpers
def validate_username(username):
    if not username or not isinstance(username, str):
        return False
    if len(username) < 3 or len(username) > 30:
        return False
    if not re.match(r'^[a-zA-Z0-9_]+$', username):
        return False
    return True

def validate_email(email):
    if not email or not isinstance(email, str):
        return False
    if len(email) > 120:
        return False
    # simple regex
    if not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
        return False
    return True

def validate_password(password):
    if not password or not isinstance(password, str):
        return False
    if len(password) < 8:
        return False
    # require at least one letter and one number
    if not re.search(r'[a-zA-Z]', password) or not re.search(r'\d', password):
        return False
    return True

@auth_bp.route('/register', methods=['POST'])
@limiter.limit(Config.RATE_LIMIT_REGISTER)
def register():
    data = request.get_json(silent=True) or {}
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')

    if not validate_username(username):
        return jsonify({'error': 'Invalid username'}), 400
    if not validate_email(email):
        return jsonify({'error': 'Invalid email'}), 400
    if not validate_password(password):
        return jsonify({'error': 'Invalid password'}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({'error': 'Username already taken'}), 409
    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'Email already registered'}), 409

    user = User(username=username, email=email, password_hash=hash_password(password))
    db.session.add(user)
    db.session.commit()

    return jsonify({'message': 'User created', 'user': user.to_dict()}), 201

@auth_bp.route('/login', methods=['POST'])
@limiter.limit(Config.RATE_LIMIT_LOGIN)
def login():
    data = request.get_json(silent=True) or {}
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({'error': 'Missing credentials'}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not verify_password(password, user.password_hash):
        return jsonify({'error': 'Invalid credentials'}), 401

    access_token = create_access_token(user.id, user.username)
    refresh_token = create_refresh_token(user.id, user.username)

    return jsonify({
        'access_token': access_token,
        'refresh_token': refresh_token,
        'token_type': 'Bearer',
        'expires_in': Config.JWT_ACCESS_TOKEN_EXPIRES
    }), 200

@auth_bp.route('/refresh', methods=['POST'])
@limiter.limit(Config.RATE_LIMIT_REFRESH)
def refresh():
    data = request.get_json(silent=True) or {}
    refresh_token = data.get('refresh_token')
    if not refresh_token:
        return jsonify({'error': 'Missing refresh token'}), 400

    try:
        payload = decode_token(refresh_token)
        if payload.get('type') != 'refresh':
            return jsonify({'error': 'Invalid token type'}), 401
        if is_token_blacklisted(payload['jti']):
            return jsonify({'error': 'Token revoked'}), 401
        user_id = int(payload['sub'])
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 401
        access_token = create_access_token(user.id, user.username)
        return jsonify({
            'access_token': access_token,
            'token_type': 'Bearer',
            'expires_in': Config.JWT_ACCESS_TOKEN_EXPIRES
        }), 200
    except TokenError as e:
        return jsonify({'error': str(e)}), 401

@auth_bp.route('/logout', methods=['POST'])
@limiter.limit(Config.RATE_LIMIT_LOGOUT)
def logout():
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return jsonify({'error': 'Missing token'}), 401
    token = auth_header.split(' ')[1]
    try:
        payload = decode_token(token)
        # Blacklist the token regardless of type (access or refresh)
        expires_at = datetime.fromtimestamp(payload['exp'], tz=timezone.utc)
        blacklist_token(payload['jti'], expires_at)
        return jsonify({'message': 'Logged out'}), 200
    except TokenError as e:
        return jsonify({'error': str(e)}), 401