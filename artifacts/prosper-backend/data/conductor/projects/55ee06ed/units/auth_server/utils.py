import re
from flask import jsonify

USERNAME_REGEX = re.compile(r'^[a-zA-Z0-9_]{3,20}$')
PASSWORD_MIN_LENGTH = 8

def validate_username(username):
    return bool(USERNAME_REGEX.match(username))

def validate_password(password):
    return len(password) >= PASSWORD_MIN_LENGTH

def error_response(message, status_code):
    return jsonify({'error': message}), status_code