import pytest
from app import create_app
from models import db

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

def test_register(client):
    response = client.post('/api/auth/register', json={
        'username': 'testuser',
        'password': 'password123'
    })
    assert response.status_code == 201
    assert response.get_json()['msg'] == 'User created successfully'

def test_register_duplicate(client):
    client.post('/api/auth/register', json={'username': 'testuser', 'password': 'password123'})
    response = client.post('/api/auth/register', json={'username': 'testuser', 'password': 'password123'})
    assert response.status_code == 409

def test_login_success(client):
    client.post('/api/auth/register', json={'username': 'testuser', 'password': 'password123'})
    response = client.post('/api/auth/login', json={'username': 'testuser', 'password': 'password123'})
    assert response.status_code == 200
    data = response.get_json()
    assert 'access_token' in data
    assert 'refresh_token' in data

def test_login_invalid(client):
    response = client.post('/api/auth/login', json={'username': 'nonexistent', 'password': 'wrong'})
    assert response.status_code == 401

def test_refresh(client):
    client.post('/api/auth/register', json={'username': 'testuser', 'password': 'password123'})
    login_resp = client.post('/api/auth/login', json={'username': 'testuser', 'password': 'password123'})
    refresh_token = login_resp.get_json()['refresh_token']
    response = client.post('/api/auth/refresh', headers={'Authorization': f'Bearer {refresh_token}'})
    assert response.status_code == 200
    assert 'access_token' in response.get_json()

def test_logout(client):
    client.post('/api/auth/register', json={'username': 'testuser', 'password': 'password123'})
    login_resp = client.post('/api/auth/login', json={'username': 'testuser', 'password': 'password123'})
    access_token = login_resp.get_json()['access_token']
    response = client.post('/api/auth/logout', headers={'Authorization': f'Bearer {access_token}'})
    assert response.status_code == 200
    # After logout, the access token should be blacklisted and rejected
    response = client.post('/api/auth/refresh', headers={'Authorization': f'Bearer {access_token}'})
    assert response.status_code == 401