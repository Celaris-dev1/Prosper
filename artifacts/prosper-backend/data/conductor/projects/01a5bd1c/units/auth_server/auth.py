import sqlite3
import bcrypt
import jwt
import datetime
import uuid
from config import Config

class UserStore:
    def __init__(self, db_path):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )''')
            conn.execute('''CREATE TABLE IF NOT EXISTS token_blacklist (
                jti TEXT PRIMARY KEY,
                expires_at TIMESTAMP NOT NULL
            )''')
            conn.commit()

    def create_user(self, username, password):
        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        with sqlite3.connect(self.db_path) as conn:
            try:
                conn.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)', (username, password_hash))
                conn.commit()
                return True
            except sqlite3.IntegrityError:
                return False

    def get_user(self, username):
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute('SELECT id, username, password_hash FROM users WHERE username = ?', (username,))
            row = cur.fetchone()
            if row:
                return {'id': row[0], 'username': row[1], 'password_hash': row[2]}
            return None

    def verify_password(self, password, password_hash):
        return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))

    def blacklist_token(self, jti, expires_at):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('INSERT INTO token_blacklist (jti, expires_at) VALUES (?, ?)', (jti, expires_at))
            conn.commit()

    def is_token_blacklisted(self, jti):
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute('SELECT 1 FROM token_blacklist WHERE jti = ?', (jti,))
            return cur.fetchone() is not None

class AuthService:
    def __init__(self, user_store):
        self.user_store = user_store

    def register(self, username, password):
        if not username or not password:
            return None, 'Username and password required'
        if len(username) < 3 or len(username) > 32:
            return None, 'Username must be 3-32 characters'
        if len(password) < 8:
            return None, 'Password must be at least 8 characters'
        if self.user_store.create_user(username, password):
            return {'message': 'User created'}, None
        return None, 'Username already exists'

    def login(self, username, password):
        user = self.user_store.get_user(username)
        if not user or not self.user_store.verify_password(password, user['password_hash']):
            return None, 'Invalid credentials'
        access_token = self._create_token(user['id'], user['username'], 'access')
        refresh_token = self._create_token(user['id'], user['username'], 'refresh')
        return {'access_token': access_token, 'refresh_token': refresh_token}, None

    def refresh(self, refresh_token):
        try:
            payload = jwt.decode(refresh_token, Config.SECRET_KEY, algorithms=[Config.JWT_ALGORITHM])
            if payload['type'] != 'refresh':
                return None, 'Invalid token type'
            if self.user_store.is_token_blacklisted(payload['jti']):
                return None, 'Token revoked'
            user = self.user_store.get_user(payload['sub'])
            if not user:
                return None, 'User not found'
            new_access = self._create_token(user['id'], user['username'], 'access')
            return {'access_token': new_access}, None
        except jwt.ExpiredSignatureError:
            return None, 'Refresh token expired'
        except jwt.InvalidTokenError:
            return None, 'Invalid refresh token'

    def logout(self, refresh_token):
        try:
            payload = jwt.decode(refresh_token, Config.SECRET_KEY, algorithms=[Config.JWT_ALGORITHM])
            if payload['type'] != 'refresh':
                return False, 'Invalid token type'
            expires_at = datetime.datetime.fromtimestamp(payload['exp'])
            self.user_store.blacklist_token(payload['jti'], expires_at)
            return True, None
        except jwt.ExpiredSignatureError:
            return False, 'Refresh token already expired'
        except jwt.InvalidTokenError:
            return False, 'Invalid refresh token'

    def _create_token(self, user_id, username, token_type):
        now = datetime.datetime.utcnow()
        if token_type == 'access':
            expires = now + datetime.timedelta(minutes=Config.ACCESS_TOKEN_EXPIRE_MINUTES)
        else:
            expires = now + datetime.timedelta(days=Config.REFRESH_TOKEN_EXPIRE_DAYS)
        payload = {
            'sub': str(user_id),
            'username': username,
            'type': token_type,
            'iat': now,
            'exp': expires,
            'jti': str(uuid.uuid4())
        }
        return jwt.encode(payload, Config.SECRET_KEY, algorithm=Config.JWT_ALGORITHM)