import os

class Config:
    SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'dev-secret-change-me')
    JWT_ALGORITHM = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES = 15
    REFRESH_TOKEN_EXPIRE_DAYS = 7
    DATABASE_PATH = os.environ.get('DATABASE_PATH', 'auth.db')
    RATE_LIMIT_REGISTER = (5, 60)  # 5 per minute
    RATE_LIMIT_LOGIN = (10, 60)    # 10 per minute