from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, current_app
from .models import db, User, TokenBlacklist
from .auth import create_access_token, create_refresh_token, decode_token, blacklist_token, token_required, TokenError
from .utils import validate_username, validate_password, error_response

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json(silent=True) or {}
    username = data.get('username', '').strip()
    password = data.get('password', '')
    if not validate_username(username):
        return error_response('Invalid username. Must be 3-20 alphanumeric/underscore characters.', 400)
    if not validate_password(password):
        return error_response('Password must be at least 8 characters.', 400)
    if User.query.filter_by(username=username).first():
        return error_response('Username already taken.', 409)
    user = User(username=username)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return jsonify({'message': 'User registered successfully', 'user': user.to_dict()}), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    username = data.get('username', '').strip()
    password = data.get('password', '')
    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return error_response('Invalid credentials.', 401)
    access_token = create_access_token(user.id, user.username)
    refresh_token = create_refresh_token(user.id, user.username)
    return jsonify({
        'access_token': access_token,
        'refresh_token': refresh_token,
        'token_type': 'Bearer',
        'expires_in': current_app.config['JWT_ACCESS_TOKEN_EXPIRES']
    }), 200

@auth_bp.route('/refresh', methods=['POST'])
def refresh():
    data = request.get_json(silent=True) or {}
    refresh_token = data.get('refresh_token', '')
    if not refresh_token:
        return error_response('refresh_token is required.', 400)
    try:
        payload = decode_token(refresh_token, expected_type='refresh')
    except TokenError as e:
        return error_response(str(e), e.status_code)
    user_id = payload['sub']
    username = payload['username']
    # Rotate refresh token: blacklist the old one and issue new pair
    blacklist_token(payload['jti'], datetime.fromtimestamp(payload['exp'], tz=timezone.utc))
    new_access = create_access_token(user_id, username)
    new_refresh = create_refresh_token(user_id, username)
    return jsonify({
        'access_token': new_access,
        'refresh_token': new_refresh,
        'token_type': 'Bearer',
        'expires_in': current_app.config['JWT_ACCESS_TOKEN_EXPIRES']
    }), 200

@auth_bp.route('/logout', methods=['POST'])
def logout():
    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        return error_response('Missing or invalid Authorization header.', 401)
    token = auth_header.split(' ')[1]
    try:
        payload = decode_token(token)  # any type
    except TokenError as e:
        return error_response(str(e), e.status_code)
    blacklist_token(payload['jti'], datetime.fromtimestamp(payload['exp'], tz=timezone.utc))
    return jsonify({'message': 'Successfully logged out.'}), 200

@auth_bp.route('/me', methods=['GET'])
@token_required
def me():
    user = User.query.get(int(request.user_id))
    if not user:
        return error_response('User not found.', 404)
    return jsonify({'user': user.to_dict()}), 200