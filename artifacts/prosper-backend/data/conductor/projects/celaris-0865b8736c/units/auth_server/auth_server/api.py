from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity, get_jwt,
)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from .core import create_user, get_user_by_username, get_user_by_email, blacklist

bp = Blueprint('auth', __name__, url_prefix='/auth')

# Rate limiter (will be initialized in app factory)
limiter = Limiter(key_func=get_remote_address)

@bp.route('/register', methods=['POST'])
@limiter.limit("5 per minute")
def register():
    data = request.get_json()
    if not data:
        return jsonify({"msg": "Missing JSON in request"}), 400
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    if not username or not email or not password:
        return jsonify({"msg": "Missing username, email, or password"}), 400
    # Validate email format (simple)
    if '@' not in email:
        return jsonify({"msg": "Invalid email"}), 400
    try:
        user = create_user(username, email, password)
    except ValueError as e:
        return jsonify({"msg": str(e)}), 409
    return jsonify({"msg": "User created", "user_id": user.id}), 201

@bp.route('/login', methods=['POST'])
@limiter.limit("10 per minute")
def login():
    data = request.get_json()
    if not data:
        return jsonify({"msg": "Missing JSON in request"}), 400
    username = data.get('username')
    password = data.get('password')
    if not username or not password:
        return jsonify({"msg": "Missing username or password"}), 400
    user = get_user_by_username(username)
    if not user or not user.verify_password(password):
        return jsonify({"msg": "Invalid credentials"}), 401
    access_token = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)
    return jsonify(access_token=access_token, refresh_token=refresh_token), 200

@bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
@limiter.limit("10 per minute")
def refresh():
    current_user_id = get_jwt_identity()
    new_access_token = create_access_token(identity=current_user_id)
    return jsonify(access_token=new_access_token), 200

@bp.route('/logout', methods=['POST'])
@jwt_required()
@limiter.limit("10 per minute")
def logout():
    jti = get_jwt()['jti']
    blacklist.add(jti)
    return jsonify({"msg": "Successfully logged out"}), 200

# Callbacks for JWT blacklist
def check_if_token_revoked(jwt_header, jwt_payload):
    jti = jwt_payload['jti']
    return blacklist.is_blacklisted(jti)