import os
import tempfile
import pytest
from persistence import get_connection, init_db, close_connection, crud

@pytest.fixture
def db_conn():
    # Create a temporary database
    tmpfile = tempfile.NamedTemporaryFile(delete=False)
    db_path = tmpfile.name
    tmpfile.close()
    conn = get_connection(db_path)
    init_db(conn)
    yield conn
    close_connection(conn)
    os.unlink(db_path)

def test_create_player(db_conn):
    player_id = crud.create_player(db_conn, "alice", "hash123")
    assert player_id > 0
    player = crud.get_player_by_id(db_conn, player_id)
    assert player["username"] == "alice"
    assert player["password_hash"] == "hash123"

def test_get_player_by_username(db_conn):
    crud.create_player(db_conn, "bob", "hash456")
    player = crud.get_player_by_username(db_conn, "bob")
    assert player is not None
    assert player["username"] == "bob"

def test_update_player(db_conn):
    player_id = crud.create_player(db_conn, "carol", "hash789")
    updated = crud.update_player(db_conn, player_id, last_login="2023-01-01 00:00:00")
    assert updated
    player = crud.get_player_by_id(db_conn, player_id)
    assert player["last_login"] == "2023-01-01 00:00:00"

def test_delete_player(db_conn):
    player_id = crud.create_player(db_conn, "dave", "hash000")
    assert crud.delete_player(db_conn, player_id)
    assert crud.get_player_by_id(db_conn, player_id) is None

def test_session_crud(db_conn):
    player_id = crud.create_player(db_conn, "eve", "hash111")
    session_id = crud.create_session(db_conn, player_id, "token123", "2023-12-31 23:59:59")
    assert session_id > 0
    session = crud.get_session(db_conn, "token123")
    assert session is not None
    assert session["player_id"] == player_id
    assert crud.delete_session(db_conn, "token123")
    assert crud.get_session(db_conn, "token123") is None

def test_inventory_add_and_get(db_conn):
    player_id = crud.create_player(db_conn, "frank", "hash222")
    crud.add_inventory_item(db_conn, player_id, "gold", 100)
    crud.add_inventory_item(db_conn, player_id, "gold", 50)
    inv = crud.get_inventory(db_conn, player_id)
    assert len(inv) == 1
    assert inv[0]["item_type"] == "gold"
    assert inv[0]["quantity"] == 150

def test_inventory_update_quantity(db_conn):
    player_id = crud.create_player(db_conn, "grace", "hash333")
    crud.add_inventory_item(db_conn, player_id, "fuel", 10)
    assert crud.update_inventory_quantity(db_conn, player_id, "fuel", 5)
    inv = crud.get_inventory(db_conn, player_id)
    assert inv[0]["quantity"] == 5

def test_world_state(db_conn):
    assert crud.set_world_state(db_conn, '{"version": 1}')
    state = crud.get_world_state(db_conn)
    assert state is not None
    assert state["state_json"] == '{"version": 1}'
    # Update
    assert crud.set_world_state(db_conn, '{"version": 2}')
    state = crud.get_world_state(db_conn)
    assert state["state_json"] == '{"version": 2}'