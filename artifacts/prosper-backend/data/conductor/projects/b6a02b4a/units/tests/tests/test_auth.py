import pytest
from httpx import AsyncClient, ASGITransport
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from auth.main import app
from auth.middleware import create_access_token

@pytest.mark.asyncio
async def test_login_success():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/auth/login", json={"username": "testuser", "password": "testpass"})
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

@pytest.mark.asyncio
async def test_login_invalid_credentials():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/auth/login", json={"username": "wrong", "password": "wrong"})
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_protected_endpoint_without_token():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/game/state")
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_protected_endpoint_with_token():
    transport = ASGITransport(app=app)
    token = create_access_token({"sub": "testuser"})
    headers = {"Authorization": f"Bearer {token}"}
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/game/state", headers=headers)
    assert response.status_code == 200

@pytest.mark.asyncio
async def test_expired_token_rejected():
    # Create an expired token
    from datetime import datetime, timedelta
    import jwt
    from auth.main import SECRET_KEY, ALGORITHM
    payload = {"sub": "testuser", "exp": datetime.utcnow() - timedelta(hours=1)}
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    headers = {"Authorization": f"Bearer {token}"}
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/game/state", headers=headers)
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_no_hardcoded_secrets():
    # Scan auth files for common secret patterns
    import re
    secret_patterns = [
        r"sk-[a-zA-Z0-9]{20,}",
        r"password\s*=\s*['\"][^'\"]+['\"]",
        r"secret\s*=\s*['\"][^'\"]+['\"]",
    ]
    auth_dir = os.path.join(os.path.dirname(__file__), '..', 'auth')
    for root, dirs, files in os.walk(auth_dir):
        for file in files:
            if file.endswith('.py'):
                path = os.path.join(root, file)
                with open(path, 'r') as f:
                    content = f.read()
                for pattern in secret_patterns:
                    assert not re.search(pattern, content), f"Potential secret in {path}"
=== FILE: tests/test_game_api.py ===
import pytest
from httpx import AsyncClient, ASGITransport
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from game.main import app
from auth.middleware import create_access_token

@pytest.fixture
def auth_header():
    token = create_access_token({"sub": "testuser"})
    return {"Authorization": f"Bearer {token}"}

@pytest.mark.asyncio
async def test_get_state(auth_header):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/game/state", headers=auth_header)
    assert response.status_code == 200
    data = response.json()
    assert "player" in data
    assert "coins" in data
    assert "score" in data

@pytest.mark.asyncio
async def test_move_player_valid(auth_header):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/game/move", json={"dx": 1, "dy": 0}, headers=auth_header)
    assert response.status_code == 200
    data = response.json()
    assert "player" in data

@pytest.mark.asyncio
async def test_move_player_invalid_direction(auth_header):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/game/move", json={"dx": 5, "dy": 0}, headers=auth_header)
    assert response.status_code == 422  # validation error

@pytest.mark.asyncio
async def test_collect_coin(auth_header):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # First get state to find a coin
        state_resp = await ac.get("/game/state", headers=auth_header)
        coin = state_resp.json()["coins"][0]
        response = await ac.post(f"/game/collect/{coin['id']}", headers=auth_header)
    assert response.status_code == 200
    data = response.json()
    assert data["collected"] is True
    assert data["score"] > 0

@pytest.mark.asyncio
async def test_collect_nonexistent_coin(auth_header):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/game/collect/99999", headers=auth_header)
    assert response.status_code == 404

@pytest.mark.asyncio
async def test_get_score(auth_header):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/game/score", headers=auth_header)
    assert response.status_code == 200
    assert "score" in response.json()

@pytest.mark.asyncio
async def test_reset_game(auth_header):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/game/reset", headers=auth_header)
    assert response.status_code == 200
    data = response.json()
    assert data["score"] == 0

@pytest.mark.asyncio
async def test_input_validation_no_sql_injection(auth_header):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Attempt SQL injection in move endpoint
        response = await ac.post("/game/move", json={"dx": 1, "dy": 0, "foo": "' OR 1=1 --"}, headers=auth_header)
    assert response.status_code == 422  # extra fields rejected
=== FILE: tests/test_rbac.py ===
import pytest
from httpx import AsyncClient, ASGITransport
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from auth.main import app
from auth.middleware import create_access_token

@pytest.fixture
def admin_token():
    return create_access_token({"sub": "admin", "role": "admin"})

@pytest.fixture
def user_token():
    return create_access_token({"sub": "user1", "role": "user"})

@pytest.mark.asyncio
async def test_admin_can_access_admin_endpoint(admin_token):
    transport = ASGITransport(app=app)
    headers = {"Authorization": f"Bearer {admin_token}"}
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/admin/stats", headers=headers)
    assert response.status_code == 200

@pytest.mark.asyncio
async def test_user_cannot_access_admin_endpoint(user_token):
    transport = ASGITransport(app=app)
    headers = {"Authorization": f"Bearer {user_token}"}
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/admin/stats", headers=headers)
    assert response.status_code == 403

@pytest.mark.asyncio
async def test_user_can_access_game_endpoint(user_token):
    transport = ASGITransport(app=app)
    headers = {"Authorization": f"Bearer {user_token}"}
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/game/state", headers=headers)
    assert response.status_code == 200

@pytest.mark.asyncio
async def test_no_token_denied():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/game/state")
    assert response.status_code == 401
=== FILE: tests/test_rate_limit.py ===
import pytest
from httpx import AsyncClient, ASGITransport
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from auth.main import app
from auth.middleware import create_access_token

@pytest.mark.asyncio
async def test_rate_limit_exceeded():
    # Use a distinct client IP to avoid interference
    headers = {"X-Forwarded-For": "10.0.0.1"}
    token = create_access_token({"sub": "ratelimituser"})
    headers["Authorization"] = f"Bearer {token}"
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        for _ in range(10):  # Assuming limit is 10 per minute
            response = await ac.get("/game/state", headers=headers)
        # The 11th request should be rate limited
        response = await ac.get("/game/state", headers=headers)
    assert response.status_code == 429

@pytest.mark.asyncio
async def test_rate_limit_not_exceeded():
    headers = {"X-Forwarded-For": "10.0.0.2"}
    token = create_access_token({"sub": "ratelimituser2"})
    headers["Authorization"] = f"Bearer {token}"
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        for _ in range(5):
            response = await ac.get("/game/state", headers=headers)
    assert response.status_code == 200
=== FILE: tests/test_frontend_build.py ===
import os
import pytest
from pathlib import Path

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"

def test_frontend_files_exist():
    assert (FRONTEND_DIR / "index.html").exists()
    assert (FRONTEND_DIR / "src" / "main.js").exists()
    assert (FRONTEND_DIR / "src" / "scenes" / "GameScene.js").exists()
    assert (FRONTEND_DIR / "src" / "scenes" / "LoginScene.js").exists()
    assert (FRONTEND_DIR / "src" / "api.js").exists()

def test_index_html_contains_required_elements():
    html = (FRONTEND_DIR / "index.html").read_text()
    assert "<canvas" in html or "phaser" in html.lower()
    assert "game-container" in html
    assert "<script" in html

def test_main_js_imports_phaser():
    main_js = (FRONTEND_DIR / "src" / "main.js").read_text()
    assert "phaser" in main_js

def test_api_js_uses_fetch_or_axios():
    api_js = (FRONTEND_DIR / "src" / "api.js").read_text()
    assert "fetch(" in api_js or "axios" in api_js

def test_game_scene_has_correct_structure():
    game_scene = (FRONTEND_DIR / "src" / "scenes" / "GameScene.js").read_text()
    assert "class GameScene" in game_scene
    assert "create(" in game_scene
    assert "update(" in game_scene

def test_login_scene_has_form():
    login_scene = (FRONTEND_DIR / "src" / "scenes" / "LoginScene.js").read_text()
    assert "class LoginScene" in login_scene
    assert "username" in login_scene
    assert "password" in login_scene

def test_no_hardcoded_secrets_in_frontend():
    # Search for common secret patterns in JS files
    import re
    for path in FRONTEND_DIR.rglob("*.js"):
        content = path.read_text()
        patterns = [
            r"sk-[a-zA-Z0-9]{20,}",
            r"api[_-]?key\s*=\s*['\"][^'\"]+['\"]",
            r"password\s*=\s*['\"][^'\"]+['\"]",
        ]
        for pattern in patterns:
            assert not re.search(pattern, content), f"Potential secret in {path}"