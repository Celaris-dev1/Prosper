from .db import get_db

# Player CRUD
def create_player(username, password_hash):
    conn = get_db()
    try:
        cur = conn.execute(
            "INSERT INTO players (username, password_hash) VALUES (?, ?)",
            (username, password_hash)
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()

def get_player_by_id(player_id):
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM players WHERE id = ?", (player_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def get_player_by_username(username):
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM players WHERE username = ?", (username,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def update_player(player_id, username=None, password_hash=None):
    conn = get_db()
    try:
        fields = []
        values = []
        if username is not None:
            fields.append("username = ?")
            values.append(username)
        if password_hash is not None:
            fields.append("password_hash = ?")
            values.append(password_hash)
        if not fields:
            return False
        fields.append("updated_at = CURRENT_TIMESTAMP")
        values.append(player_id)
        cur = conn.execute(f"UPDATE players SET {', '.join(fields)} WHERE id = ?", values)
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()

def delete_player(player_id):
    conn = get_db()
    try:
        cur = conn.execute("DELETE FROM players WHERE id = ?", (player_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()

# Session CRUD
def create_session(session_id, player_id, expires_at):
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO sessions (id, player_id, expires_at) VALUES (?, ?, ?)",
            (session_id, player_id, expires_at)
        )
        conn.commit()
        return session_id
    finally:
        conn.close()

def get_session(session_id):
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def delete_session(session_id):
    conn = get_db()
    try:
        cur = conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()

def delete_expired_sessions():
    conn = get_db()
    try:
        cur = conn.execute("DELETE FROM sessions WHERE expires_at < CURRENT_TIMESTAMP")
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()

# Inventory CRUD
def add_item_to_inventory(player_id, item_id, quantity=1):
    conn = get_db()
    try:
        cur = conn.execute(
            "INSERT INTO inventory (player_id, item_id, quantity) VALUES (?, ?, ?) "
            "ON CONFLICT(player_id, item_id) DO UPDATE SET quantity = quantity + excluded.quantity",
            (player_id, item_id, quantity)
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()

def get_inventory(player_id):
    conn = get_db()
    try:
        rows = conn.execute("SELECT item_id, quantity FROM inventory WHERE player_id = ?", (player_id,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def update_inventory_item(player_id, item_id, quantity):
    conn = get_db()
    try:
        cur = conn.execute(
            "UPDATE inventory SET quantity = ? WHERE player_id = ? AND item_id = ?",
            (quantity, player_id, item_id)
        )
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()

def remove_inventory_item(player_id, item_id):
    conn = get_db()
    try:
        cur = conn.execute("DELETE FROM inventory WHERE player_id = ? AND item_id = ?", (player_id, item_id))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()

# World state CRUD
def set_world_state(key, value):
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO world_state (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = CURRENT_TIMESTAMP",
            (key, value)
        )
        conn.commit()
    finally:
        conn.close()

def get_world_state(key):
    conn = get_db()
    try:
        row = conn.execute("SELECT value FROM world_state WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None
    finally:
        conn.close()

def delete_world_state(key):
    conn = get_db()
    try:
        cur = conn.execute("DELETE FROM world_state WHERE key = ?", (key,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()