from flask import Flask, request, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from config import Config
from database import init_db, create_user, get_user_by_username, get_user_by_id
from auth import hash_password, verify_password, generate_token, decode_token, blacklist_token
from functools import wraps

app = Flask(__name__)
app.config.from_object(Config)

limiter = Limiter(
    app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)

init_db()

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token or not token.startswith('Bearer '):
            return jsonify({'error': 'Missing or invalid token'}), 401
        token = token.split(' ')[1]
        payload = decode_token(token)
        if not payload:
            return jsonify({'error': 'Invalid or expired token'}), 401
        if payload.get('type') != 'access':
            return jsonify({'error': 'Token type must be access'}), 401
        request.user_id = int(payload['sub'])
        request.username = payload['username']
        return f(*args, **kwargs)
    return decorated

@app.route('/register', methods=['POST'])
@limiter.limit(Config.RATE_LIMIT_REGISTER)
def register():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid JSON'}), 400
    username = data.get('username')
    password = data.get('password')
    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400
    if len(username) < 3 or len(username) > 32:
        return jsonify({'error': 'Username must be between 3 and 32 characters'}), 400
    if len(password) < 8:
        return jsonify({'error': 'Password must be at least 8 characters'}), 400
    password_hash = hash_password(password)
    user_id = create_user(username, password_hash)
    if user_id is None:
        return jsonify({'error': 'Username already exists'}), 409
    return jsonify({'message': 'User created', 'user_id': user_id}), 201

@app.route('/login', methods=['POST'])
@limiter.limit(Config.RATE_LIMIT_LOGIN)
def login():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid JSON'}), 400
    username = data.get('username')
    password = data.get('password')
    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400
    user = get_user_by_username(username)
    if not user or not verify_password(password, user['password_hash']):
        return jsonify({'error': 'Invalid credentials'}), 401
    access_token, access_jti, access_exp = generate_token(user['id'], user['username'], 'access')
    refresh_token, refresh_jti, refresh_exp = generate_token(user['id'], user['username'], 'refresh')
    return jsonify({
        'access_token': access_token,
        'refresh_token': refresh_token,
        'token_type': 'Bearer',
        'expires_in': Config.JWT_EXPIRY_HOURS * 3600
    }), 200

@app.route('/refresh', methods=['POST'])
@limiter.limit(Config.RATE_LIMIT_REFRESH)
def refresh():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid JSON'}), 400
    refresh_token = data.get('refresh_token')
    if not refresh_token:
        return jsonify({'error': 'refresh_token required'}), 400
    payload = decode_token(refresh_token)
    if not payload:
        return jsonify({'error': 'Invalid or expired refresh token'}), 401
    if payload.get('type') != 'refresh':
        return jsonify({'error': 'Token type must be refresh'}), 401
    user_id = int(payload['sub'])
    user = get_user_by_id(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    blacklist_token(payload['jti'], payload['exp'])
    access_token, access_jti, access_exp = generate_token(user['id'], user['username'], 'access')
    new_refresh_token, new_refresh_jti, new_refresh_exp = generate_token(user['id'], user['username'], 'refresh')
    return jsonify({
        'access_token': access_token,
        'refresh_token': new_refresh_token,
        'token_type': 'Bearer',
        'expires_in': Config.JWT_EXPIRY_HOURS * 3600
    }), 200

@app.route('/logout', methods=['POST'])
@limiter.limit(Config.RATE_LIMIT_LOGOUT)
@token_required
def logout():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid JSON'}), 400
    refresh_token = data.get('refresh_token')
    if not refresh_token:
        return jsonify({'error': 'refresh_token required'}), 400
    payload = decode_token(refresh_token)
    if payload:
        blacklist_token(payload['jti'], payload['exp'])
    auth_header = request.headers.get('Authorization')
    if auth_header and auth_header.startswith('Bearer '):
        access_token = auth_header.split(' ')[1]
        access_payload = decode_token(access_token)
        if access_payload:
            blacklist_token(access_payload['jti'], access_payload['exp'])
    return jsonify({'message': 'Logged out'}), 200

if __name__ == '__main__':
    app.run(debug=True)
