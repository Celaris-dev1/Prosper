import pytest
from app import create_app
from models import db, User, TokenBlocklist

@pytest.fixture
def app():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.app_context():
        db.create_all()
    yield app

@pytest.fixture
def client(app):
    return app.test_client()

def test_register_success(client):
    response = client.post('/auth/register', json={'email': 'test@example.com', 'password': 'Password1'})
    assert response.status_code == 201
    assert response.get_json()['msg'] == 'User created'

def test_register_invalid_email(client):
    response = client.post('/auth/register', json={'email': 'invalid', 'password': 'Password1'})
    assert response.status_code == 400

def test_register_weak_password(client):
    response = client.post('/auth/register', json={'email': 'test@example.com', 'password': 'weak'})
    assert response.status_code == 400

def test_register_duplicate_email(client):
    client.post('/auth/register', json={'email': 'test@example.com', 'password': 'Password1'})
    response = client.post('/auth/register', json={'email': 'test@example.com', 'password': 'Password1'})
    assert response.status_code == 409

def test_login_success(client):
    client.post('/auth/register', json={'email': 'test@example.com', 'password': 'Password1'})
    response = client.post('/auth/login', json={'email': 'test@example.com', 'password': 'Password1'})
    assert response.status_code == 200
    assert 'access_token' in response.get_json()
    assert 'refresh_token' in response.get_json()

def test_login_invalid_credentials(client):
    response = client.post('/auth/login', json={'email': 'test@example.com', 'password': 'wrong'})
    assert response.status_code == 401

def test_refresh(client):
    client.post('/auth/register', json={'email': 'test@example.com', 'password': 'Password1'})
    login_resp = client.post('/auth/login', json={'email': 'test@example.com', 'password': 'Password1'})
    refresh_token = login_resp.get_json()['refresh_token']
    response = client.post('/auth/refresh', headers={'Authorization': f'Bearer {refresh_token}'})
    assert response.status_code == 200
    assert 'access_token' in response.get_json()

def test_logout(client):
    client.post('/auth/register', json={'email': 'test@example.com', 'password': 'Password1'})
    login_resp = client.post('/auth/login', json={'email': 'test@example.com', 'password': 'Password1'})
    access_token = login_resp.get_json()['access_token']
    response = client.post('/auth/logout', headers={'Authorization': f'Bearer {access_token}'})
    assert response.status_code == 200
    # After logout, the access token should be revoked
    response2 = client.post('/auth/logout', headers={'Authorization': f'Bearer {access_token}'})
    assert response2.status_code == 401

def test_rate_limit(client):
    # Register a user first
    client.post('/auth/register', json={'email': 'test@example.com', 'password': 'Password1'})
    # Attempt login 6 times (limit is 5 per minute)
    for _ in range(5):
        client.post('/auth/login', json={'email': 'test@example.com', 'password': 'Password1'})
    response = client.post('/auth/login', json={'email': 'test@example.com', 'password': 'Password1'})
    assert response.status_code == 429