import pytest
from app import create_app
from config import Config

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    SECRET_KEY = 'test-secret'
    JWT_ACCESS_TOKEN_EXPIRES = 60
    JWT_REFRESH_TOKEN_EXPIRES = 120
    RATELIMIT_ENABLED = False

@pytest.fixture
def app():
    app = create_app(TestConfig)
    yield app

@pytest.fixture
def client(app):
    return app.test_client()

def test_register(client):
    resp = client.post('/api/auth/register', json={'username': 'testuser', 'password': 'password123'})
    assert resp.status_code == 201
    data = resp.get_json()
    assert data['user']['username'] == 'testuser'

def test_register_duplicate(client):
    client.post('/api/auth/register', json={'username': 'testuser', 'password': 'password123'})
    resp = client.post('/api/auth/register', json={'username': 'testuser', 'password': 'password123'})
    assert resp.status_code == 409

def test_register_invalid_username(client):
    resp = client.post('/api/auth/register', json={'username': 'ab', 'password': 'password123'})
    assert resp.status_code == 400

def test_register_short_password(client):
    resp = client.post('/api/auth/register', json={'username': 'validuser', 'password': 'short'})
    assert resp.status_code == 400

def test_login_success(client):
    client.post('/api/auth/register', json={'username': 'testuser', 'password': 'password123'})
    resp = client.post('/api/auth/login', json={'username': 'testuser', 'password': 'password123'})
    assert resp.status_code == 200
    data = resp.get_json()
    assert 'access_token' in data
    assert 'refresh_token' in data

def test_login_invalid(client):
    resp = client.post('/api/auth/login', json={'username': 'nouser', 'password': 'password123'})
    assert resp.status_code == 401

def test_refresh(client):
    client.post('/api/auth/register', json={'username': 'testuser', 'password': 'password123'})
    login_resp = client.post('/api/auth/login', json={'username': 'testuser', 'password': 'password123'})
    refresh_token = login_resp.get_json()['refresh_token']
    resp = client.post('/api/auth/refresh', json={'refresh_token': refresh_token})
    assert resp.status_code == 200
    data = resp.get_json()
    assert 'access_token' in data
    assert 'refresh_token' in data

def test_refresh_invalid(client):
    resp = client.post('/api/auth/refresh', json={'refresh_token': 'invalid'})
    assert resp.status_code == 401

def test_me_authenticated(client):
    client.post('/api/auth/register', json={'username': 'testuser', 'password': 'password123'})
    login_resp = client.post('/api/auth/login', json={'username': 'testuser', 'password': 'password123'})
    access_token = login_resp.get_json()['access_token']
    resp = client.get('/api/auth/me', headers={'Authorization': f'Bearer {access_token}'})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['user']['username'] == 'testuser'

def test_me_unauthenticated(client):
    resp = client.get('/api/auth/me')
    assert resp.status_code == 401

def test_logout(client):
    client.post('/api/auth/register', json={'username': 'testuser', 'password': 'password123'})
    login_resp = client.post('/api/auth/login', json={'username': 'testuser', 'password': 'password123'})
    access_token = login_resp.get_json()['access_token']
    resp = client.post('/api/auth/logout', headers={'Authorization': f'Bearer {access_token}'})
    assert resp.status_code == 200
    # After logout, access token should be blacklisted
    resp = client.get('/api/auth/me', headers={'Authorization': f'Bearer {access_token}'})
    assert resp.status_code == 401

def test_rate_limiting():
    class RateLimitConfig(TestConfig):
        RATELIMIT_ENABLED = True
        RATELIMIT_DEFAULT = '3 per minute'
    app = create_app(RateLimitConfig)
    client = app.test_client()
    for i in range(3):
        resp = client.post('/api/auth/register', json={'username': f'user{i}', 'password': 'password123'})
        assert resp.status_code == 201
    resp = client.post('/api/auth/register', json={'username': 'user4', 'password': 'password123'})
    assert resp.status_code == 429