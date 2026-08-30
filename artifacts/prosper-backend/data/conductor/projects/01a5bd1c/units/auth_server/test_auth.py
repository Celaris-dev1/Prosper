import unittest
import json
import sqlite3
from config import Config
from app import app, user_store, auth_service

class AuthTestCase(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True
        # Clean database
        with sqlite3.connect(Config.DATABASE_PATH) as conn:
            conn.execute('DELETE FROM users')
            conn.execute('DELETE FROM token_blacklist')
            conn.commit()

    def test_register(self):
        response = self.app.post('/register', json={'username': 'testuser', 'password': 'password123'})
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertEqual(data['message'], 'User created')

    def test_register_duplicate(self):
        self.app.post('/register', json={'username': 'testuser', 'password': 'password123'})
        response = self.app.post('/register', json={'username': 'testuser', 'password': 'password123'})
        self.assertEqual(response.status_code, 400)
        self.assertIn('Username already exists', response.data.decode())

    def test_login_success(self):
        self.app.post('/register', json={'username': 'testuser', 'password': 'password123'})
        response = self.app.post('/login', json={'username': 'testuser', 'password': 'password123'})
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('access_token', data)
        self.assertIn('refresh_token', data)

    def test_login_invalid(self):
        response = self.app.post('/login', json={'username': 'nouser', 'password': 'wrongpass'})
        self.assertEqual(response.status_code, 401)

    def test_refresh(self):
        self.app.post('/register', json={'username': 'testuser', 'password': 'password123'})
        login_resp = self.app.post('/login', json={'username': 'testuser', 'password': 'password123'})
        refresh_token = json.loads(login_resp.data)['refresh_token']
        response = self.app.post('/refresh', json={'refresh_token': refresh_token})
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('access_token', data)

    def test_logout(self):
        self.app.post('/register', json={'username': 'testuser', 'password': 'password123'})
        login_resp = self.app.post('/login', json={'username': 'testuser', 'password': 'password123'})
        refresh_token = json.loads(login_resp.data)['refresh_token']
        response = self.app.post('/logout', json={'refresh_token': refresh_token})
        self.assertEqual(response.status_code, 200)
        # After logout, refresh should fail
        response = self.app.post('/refresh', json={'refresh_token': refresh_token})
        self.assertEqual(response.status_code, 401)

    def test_me_requires_token(self):
        response = self.app.get('/me')
        self.assertEqual(response.status_code, 401)

    def test_me_with_token(self):
        self.app.post('/register', json={'username': 'testuser', 'password': 'password123'})
        login_resp = self.app.post('/login', json={'username': 'testuser', 'password': 'password123'})
        access_token = json.loads(login_resp.data)['access_token']
        response = self.app.get('/me', headers={'Authorization': f'Bearer {access_token}'})
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['username'], 'testuser')

if __name__ == '__main__':
    unittest.main()