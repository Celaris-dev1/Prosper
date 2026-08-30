import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-prod')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', 'sqlite:///auth.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_ACCESS_TOKEN_EXPIRES = int(os.environ.get('JWT_ACCESS_TOKEN_EXPIRES', 900))  # 15 min
    JWT_REFRESH_TOKEN_EXPIRES = int(os.environ.get('JWT_REFRESH_TOKEN_EXPIRES', 86400 * 7))  # 7 days
    JWT_ALGORITHM = 'HS256'
    RATE_LIMIT_REGISTER = os.environ.get('RATE_LIMIT_REGISTER', '5 per minute')
    RATE_LIMIT_LOGIN = os.environ.get('RATE_LIMIT_LOGIN', '5 per minute')
    RATE_LIMIT_REFRESH = os.environ.get('RATE_LIMIT_REFRESH', '10 per minute')
    RATE_LIMIT_LOGOUT = os.environ.get('RATE_LIMIT_LOGOUT', '10 per minute')