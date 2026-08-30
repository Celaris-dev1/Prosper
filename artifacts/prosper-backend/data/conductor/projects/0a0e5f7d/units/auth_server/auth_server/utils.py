import re
from flask import jsonify


def error_response(message, status_code):
    return jsonify({'error': message}), status_code


def validate_registration(data):
    errors = []
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    if not username or not isinstance(username, str) or len(username) < 3 or len(username) > 80:
        errors.append('Username must be between 3 and 80 characters')
    if not email or not isinstance(email, str) or not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
        errors.append('Valid email is required')
    if not password or not isinstance(password, str) or len(password) < 8:
        errors.append('Password must be at least 8 characters')
    return errors


def validate_login(data):
    errors = []
    username_or_email = data.get('username_or_email')
    password = data.get('password')
    if not username_or_email or not isinstance(username_or_email, str):
        errors.append('Username or email is required')
    if not password or not isinstance(password, str):
        errors.append('Password is required')
    return errors