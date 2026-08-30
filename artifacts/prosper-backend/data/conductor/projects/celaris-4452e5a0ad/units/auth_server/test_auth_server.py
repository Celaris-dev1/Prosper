import pytest
from auth_server import create_app
from auth_server.core import user_store, blacklist

@pytest.fixture
def app():
    app = create_app()
    app.config['TESTING'] = True
    # Clear stores before each test
    user_store.clear()
    blacklist._blacklist.clear()
    return app

@pytest.fixture
def client(app):
    return app.test_client()

def test_register(client):
    response = client.post('/auth/register', json={
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'password123'
    })
    assert response.status_code == 201
    data = response.get_json()
    assert 'user_id' in data

def test_register_duplicate(client):
    client.post('/auth/register', json={
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'password123'
    })
    response = client.post('/auth/register', json={
        'username': 'testuser',
        'email': 'test2@example.com',
        'password': 'password123'
    })
    assert response.status_code == 409

def test_login_success(client):
    client.post('/auth/register', json={
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'password123'
    })
    response = client.post('/auth/login', json={
        'username': 'testuser',
        'password': 'password123'
    })
    assert response.status_code == 200
    data = response.get_json()
    assert 'access_token' in data
    assert 'refresh_token' in data

def test_login_invalid(client):
    response = client.post('/auth/login', json={
        'username': 'nonexistent',
        'password': 'wrong'
    })
    assert response.status_code == 401

def test_refresh(client):
    client.post('/auth/register', json={
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'password123'
    })
    login_resp = client.post('/auth/login', json={
        'username': 'testuser',
        'password': 'password123'
    })
    refresh_token = login_resp.get_json()['refresh_token']
    response = client.post('/auth/refresh', headers={'Authorization': f'Bearer {refresh_token}'})
    assert response.status_code == 200
    assert 'access_token' in response.get_json()

def test_logout(client):
    client.post('/auth/register', json={
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'password123'
    })
    login_resp = client.post('/auth/login', json={
        'username': 'testuser',
        'password': 'password123'
    })
    access_token = login_resp.get_json()['access_token']
    response = client.post('/auth/logout', headers={'Authorization': f'Bearer {access_token}'})
    assert response.status_code == 200
    # After logout, access token should be revoked
    response = client.post('/auth/refresh', headers={'Authorization': f'Bearer {access_token}'})
    assert response.status_code == 401

def test_rate_limit(client):
    # Register and login to get token
    client.post('/auth/register', json={
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'password123'
    })
    # Send 6 requests to /auth/login (limit is 10 per minute, so 6 should be fine)
    for _ in range(6):
        response = client.post('/auth/login', json={
            'username': 'testuser',
            'password': 'password123'
        })
        assert response.status_code == 200
    # Now send 5 more to exceed limit? Actually limit is 10 per minute, so 11th should fail
    # But we already sent 6, so 5 more = 11, should get 429
    for _ in range(5):
        response = client.post('/auth/login', json={
            'username': 'testuser',
            'password': 'password123'
        })
        assert response.status_code == 200
    # Now 12th should be rate limited
    response = client.post('/auth/login', json={
        'username': 'testuser',
        'password': 'password123'
    })
    assert response.status_code == 429