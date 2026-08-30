from flask import Flask, request, jsonify, g
from functools import wraps
import time
import jwt
from config import Config
from auth import UserStore, AuthService

app = Flask(__name__)
user_store = UserStore(Config.DATABASE_PATH)
auth_service = AuthService(user_store)

# Simple in-memory rate limiting
rate_limit_store = {}

def rate_limit(limit, window):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            ip = request.remote_addr
            now = time.time()
            key = f"{ip}:{f.__name__}"
            if key not in rate_limit_store:
                rate_limit_store[key] = []
            # Remove old entries
            rate_limit_store[key] = [t for t in rate_limit_store[key] if now - t < window]
            if len(rate_limit_store[key]) >= limit:
                return jsonify({'error': 'Rate limit exceeded'}), 429
            rate_limit_store[key].append(now)
            return f(*args, **kwargs)
        return wrapper
    return decorator

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token or not token.startswith('Bearer '):
            return jsonify({'error': 'Missing or invalid token'}), 401
        token = token.split(' ')[1]
        try:
            payload = jwt.decode(token, Config.SECRET_KEY, algorithms=[Config.JWT_ALGORITHM])
            if payload['type'] != 'access':
                return jsonify({'error': 'Invalid token type'}), 401
            if user_store.is_token_blacklisted(payload['jti']):
                return jsonify({'error': 'Token revoked'}), 401
            g.user_id = payload['sub']
            g.username = payload['username']
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid token'}), 401
        return f(*args, **kwargs)
    return decorated

@app.route('/register', methods=['POST'])
@rate_limit(*Config.RATE_LIMIT_REGISTER)
def register():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid JSON'}), 400
    username = data.get('username')
    password = data.get('password')
    result, error = auth_service.register(username, password)
    if error:
        return jsonify({'error': error}), 400
    return jsonify(result), 201

@app.route('/login', methods=['POST'])
@rate_limit(*Config.RATE_LIMIT_LOGIN)
def login():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid JSON'}), 400
    username = data.get('username')
    password = data.get('password')
    result, error = auth_service.login(username, password)
    if error:
        return jsonify({'error': error}), 401
    return jsonify(result), 200

@app.route('/refresh', methods=['POST'])
def refresh():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid JSON'}), 400
    refresh_token = data.get('refresh_token')
    if not refresh_token:
        return jsonify({'error': 'refresh_token required'}), 400
    result, error = auth_service.refresh(refresh_token)
    if error:
        return jsonify({'error': error}), 401
    return jsonify(result), 200

@app.route('/logout', methods=['POST'])
def logout():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid JSON'}), 400
    refresh_token = data.get('refresh_token')
    if not refresh_token:
        return jsonify({'error': 'refresh_token required'}), 400
    success, error = auth_service.logout(refresh_token)
    if not success:
        return jsonify({'error': error}), 400
    return jsonify({'message': 'Logged out'}), 200

@app.route('/me', methods=['GET'])
@token_required
def me():
    return jsonify({'user_id': g.user_id, 'username': g.username}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)