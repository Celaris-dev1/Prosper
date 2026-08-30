import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps
import jwt
from flask import current_app, request, jsonify
from .models import TokenBlacklist, db

class TokenError(Exception):
    def __init__(self, message, status_code=401):
        super().__init__(message)
        self.status_code = status_code

def _generate_jti():
    return str(uuid.uuid4())

def create_access_token(user_id, username):
    now = datetime.now(timezone.utc)
    payload = {
        'sub': str(user_id),
        'username': username,
        'type': 'access',
        'iat': now,
        'exp': now + timedelta(seconds=current_app.config['JWT_ACCESS_TOKEN_EXPIRES']),
        'jti': _generate_jti()
    }
    return jwt.encode(payload, current_app.config['SECRET_KEY'], algorithm='HS256')

def create_refresh_token(user_id, username):
    now = datetime.now(timezone.utc)
    payload = {
        'sub': str(user_id),
        'username': username,
        'type': 'refresh',
        'iat': now,
        'exp': now + timedelta(seconds=current_app.config['JWT_REFRESH_TOKEN_EXPIRES']),
        'jti': _generate_jti()
    }
    return jwt.encode(payload, current_app.config['SECRET_KEY'], algorithm='HS256')

def decode_token(token, expected_type=None):
    try:
        payload = jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=['HS256'])
    except jwt.ExpiredSignatureError:
        raise TokenError('Token expired', 401)
    except jwt.InvalidTokenError:
        raise TokenError('Invalid token', 401)
    if expected_type and payload.get('type') != expected_type:
        raise TokenError('Invalid token type', 401)
    if is_token_blacklisted(payload['jti']):
        raise TokenError('Token revoked', 401)
    return payload

def blacklist_token(jti, expires_at):
    entry = TokenBlacklist(jti=jti, expires_at=expires_at)
    db.session.add(entry)
    db.session.commit()

def is_token_blacklisted(jti):
    return TokenBlacklist.query.filter_by(jti=jti).first() is not None

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Missing or invalid Authorization header'}), 401
        token = auth_header.split(' ')[1]
        try:
            payload = decode_token(token, expected_type='access')
        except TokenError as e:
            return jsonify({'error': str(e)}), e.status_code
        request.user_id = payload['sub']
        request.username = payload['username']
        return f(*args, **kwargs)
    return decorated