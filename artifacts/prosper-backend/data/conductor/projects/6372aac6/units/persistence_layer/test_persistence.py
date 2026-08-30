import os
import sys
import tempfile
import pytest

# Set DB path to a temporary file before importing db
tmp_db_path = tempfile.mktemp(suffix=".db")
os.environ["CELARIS_DB_PATH"] = tmp_db_path

from db import init_db, get_connection, db_connection
import crud

@pytest.fixture(autouse=True)
def setup_db():
    init_db()
    yield
    # Clean up after test
    conn = get_connection()
    conn.execute("DELETE FROM players")
    conn.execute("DELETE FROM sessions")
    conn.execute("DELETE FROM inventory")
    conn.execute("DELETE FROM world_state")
    conn.commit()
    conn.close()

def test_wal_mode_enabled():
    conn = get_connection()
    result = conn.execute("PRAGMA journal_mode").fetchone()
    assert result[0] == "wal"
    conn.close()

def test_create_and_get_player():
    player_id = crud.create_player("alice", "alice@example.com", "hash123")
    player = crud.get_player(player_id)
    assert player is not None
    assert player.username == "alice"
    assert player.email == "alice@example.com"
    assert player.password_hash == "hash123"

def test_get_player_by_username():
    crud.create_player("bob", "bob@example.com", "hash456")
    player = crud.get_player_by_username("bob")
    assert player is not None
    assert player.email == "bob@example.com"

def test_update_player():
    player_id = crud.create_player("carol", "carol@example.com", "hash789")
    assert crud.update_player(player_id, email="carol_new@example.com") is True
    player = crud.get_player(player_id)
    assert player.email == "carol_new@example.com"

def test_delete_player():
    player_id = crud.create_player("dave", "dave@example.com", "hash101")
    assert crud.delete_player(player_id) is True
    assert crud.get_player(player_id) is None

def test_session_crud():
    player_id = crud.create_player("eve", "eve@example.com", "hash102")
    token = "token123"
    expires_at = "2025-12-31 23:59:59"
    crud.create_session(token, player_id, expires_at)
    session = crud.get_session(token)
    assert session is not None
    assert session.player_id == player_id
    assert crud.delete_session(token) is True
    assert crud.get_session(token) is None

def test_inventory_crud():
    player_id = crud.create_player("frank", "frank@example.com", "hash103")
    item_id = crud.add_inventory_item(player_id, "laser", 5, '{"power": 10}')
    items = crud.get_inventory(player_id)
    assert len(items) == 1
    assert items[0].item_type == "laser"
    assert items[0].quantity == 5
    assert crud.update_inventory_quantity(item_id, 10) is True
    items = crud.get_inventory(player_id)
    assert items[0].quantity == 10
    assert crud.delete_inventory_item(item_id) is True
    assert len(crud.get_inventory(player_id)) == 0

def test_world_state_crud():
    crud.set_world_state("galaxy", "Milky Way")
    state = crud.get_world_state("galaxy")
    assert state is not None
    assert state.value == "Milky Way"
    crud.set_world_state("galaxy", "Andromeda")
    state = crud.get_world_state("galaxy")
    assert state.value == "Andromeda"
    assert crud.delete_world_state("galaxy") is True
    assert crud.get_world_state("galaxy") is None