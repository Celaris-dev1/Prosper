import pytest
from main import create_app
from database import init_db
from models import db

@pytest.fixture
def app():
    app = create_app()
    app.config['TESTING'] = True
    app.config['DATABASE_URL'] = 'sqlite:///:memory:'
    with app.app_context():
        init_db(app.config['DATABASE_URL'])
        db.create_all()
    yield app

@pytest.fixture
def client(app):
    return app.test_client()

def test_register(client):
    response = client.post('/auth/register', json={
        'email': 'test@example.com',
        'password': 'password123'
    })
    assert response.status_code == 201

def test_register_duplicate(client):
    client.post('/auth/register', json={
        'email': 'test@example.com',
        'password': 'password123'
    })
    response = client.post('/auth/register', json={
        'email': 'test@example.com',
        'password': 'password123'
    })
    assert response.status_code == 409

def test_login_success(client):
    client.post('/auth/register', json={
        'email': 'test@example.com',
        'password': 'password123'
    })
    response = client.post('/auth/login', json={
        'email': 'test@example.com',
        'password': 'password123'
    })
    assert response.status_code == 200
    assert 'access_token' in response.get_json()
    assert 'refresh_token' in response.get_json()

def test_login_invalid(client):
    response = client.post('/auth/login', json={
        'email': 'test@example.com',
        'password': 'wrong'
    })
    assert response.status_code == 401

def test_refresh(client):
    client.post('/auth/register', json={
        'email': 'test@example.com',
        'password': 'password123'
    })
    login_resp = client.post('/auth/login', json={
        'email': 'test@example.com',
        'password': 'password123'
    })
    refresh_token = login_resp.get_json()['refresh_token']
    response = client.post('/auth/refresh', json={'refresh_token': refresh_token})
    assert response.status_code == 200
    assert 'access_token' in response.get_json()

def test_logout(client):
    client.post('/auth/register', json={
        'email': 'test@example.com',
        'password': 'password123'
    })
    login_resp = client.post('/auth/login', json={
        'email': 'test@example.com',
        'password': 'password123'
    })
    access_token = login_resp.get_json()['access_token']
    response = client.post('/auth/logout', json={'access_token': access_token})
    assert response.status_code == 200

def test_rate_limit(client):
    for _ in range(6):
        client.post('/auth/register', json={
            'email': 'test@example.com',
            'password': 'password123'
        })
    response = client.post('/auth/register', json={
        'email': 'test@example.com',
        'password': 'password123'
    })
    assert response.status_code == 429