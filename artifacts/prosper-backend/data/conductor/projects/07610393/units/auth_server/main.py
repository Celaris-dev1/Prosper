import os
from flask import Flask
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from database import init_db
from auth_routes import auth_bp

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-change-me')
    app.config['JWT_EXPIRATION'] = int(os.environ.get('JWT_EXPIRATION', 3600))
    app.config['JWT_REFRESH_EXPIRATION'] = int(os.environ.get('JWT_REFRESH_EXPIRATION', 86400))
    app.config['DATABASE_URL'] = os.environ.get('DATABASE_URL', 'sqlite:///auth.db')

    # Initialize database
    init_db(app.config['DATABASE_URL'])

    # Rate limiter
    limiter = Limiter(
        get_remote_address,
        app=app,
        default_limits=["200 per day", "50 per hour"],
        storage_uri="memory://",
    )

    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix='/auth')

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000)