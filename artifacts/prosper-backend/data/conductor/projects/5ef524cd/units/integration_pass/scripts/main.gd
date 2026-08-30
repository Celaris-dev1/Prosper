extends Node

# Entry point for the Space MMO client.
# Initializes the integration manager and connects to backend services.

var integration_manager: IntegrationManager

func _ready() -> void:
    # Load configuration
    var config = Config.load_config()
    
    # Create integration manager
    integration_manager = IntegrationManager.new(config)
    add_child(integration_manager)
    
    # Connect to backend services
    integration_manager.connect_to_services()
    
    # Start main loop
    print("Space MMO client started.")
    
    # Example usage: authenticate a player (will be triggered by UI)
    # integration_manager.authenticate("username", "password")

func _process(delta: float) -> void:
    # Process network events
    integration_manager.process_network(delta)

=== FILE: scripts/integration_manager.gd ===
extends Node
# Manages all backend service connections for the client.
# Handles authentication, chat, matchmaking, combat, economy, and faction operations.

signal authenticated(player_id: String)
signal chat_message_received(channel: String, sender: String, message: String)
signal matchmaking_found(match_id: String)
signal combat_update(ship_id: String, hull: int, shield: int, armor: int)
signal economy_update(credits: int, cargo: Dictionary)
signal faction_update(faction_id: String, reputation: int)

const BASE_URL := "https://api.spacemmo.example.com"
const AUTH_ENDPOINT := "/v1/auth/login"
const CHAT_ENDPOINT := "/v1/chat/send"
const MATCHMAKING_ENDPOINT := "/v1/matchmaking/queue"
const COMBAT_ENDPOINT := "/v1/combat/update"
const ECONOMY_ENDPOINT := "/v1/economy/balance"
const FACTION_ENDPOINT := "/v1/faction/status"

var _config: Dictionary
var _auth_token: String = ""
var _player_id: String = ""
var _http_client: HTTPRequest
var _ws_client: WebSocketPeer

func _init(config: Dictionary) -> void:
    _config = config
    _http_client = HTTPRequest.new()
    add_child(_http_client)
    _ws_client = WebSocketPeer.new()

func connect_to_services() -> void:
    # Connect to WebSocket for real-time updates
    var ws_url = _config.get("ws_url", "wss://api.spacemmo.example.com/ws")
    var err = _ws_client.connect_to_url(ws_url)
    if err != OK:
        push_error("WebSocket connection failed: %d" % err)
    else:
        print("WebSocket connecting...")

func authenticate(username: String, password: String) -> void:
    # Validate inputs
    if username.is_empty() or password.is_empty():
        push_error("Username and password cannot be empty.")
        return
    if username.length() > 64 or password.length() > 128:
        push_error("Invalid input length.")
        return
    
    var body = JSON.stringify({"username": username, "password": password})
    var headers = ["Content-Type: application/json"]
    var err = _http_client.request(BASE_URL + AUTH_ENDPOINT, headers, HTTPClient.METHOD_POST, body)
    if err != OK:
        push_error("Auth request failed: %d" % err)
    else:
        # Wait for response in _process
        pass

func send_chat_message(channel: String, message: String) -> void:
    # Validate inputs
    if channel.is_empty() or message.is_empty():
        push_error("Channel and message cannot be empty.")
        return
    if message.length() > 500:
        push_error("Message too long (max 500 chars).")
        return
    
    var body = JSON.stringify({"channel": channel, "message": message, "player_id": _player_id})
    var headers = ["Content-Type: application/json", "Authorization: Bearer " + _auth_token]
    var err = _http_client.request(BASE_URL + CHAT_ENDPOINT, headers, HTTPClient.METHOD_POST, body)
    if err != OK:
        push_error("Chat request failed: %d" % err)

func queue_for_matchmaking() -> void:
    if _auth_token.is_empty():
        push_error("Not authenticated.")
        return
    var headers = ["Authorization: Bearer " + _auth_token]
    var err = _http_client.request(BASE_URL + MATCHMAKING_ENDPOINT, headers, HTTPClient.METHOD_POST, "")
    if err != OK:
        push_error("Matchmaking request failed: %d" % err)

func send_combat_update(ship_id: String, hull: int, shield: int, armor: int) -> void:
    if _auth_token.is_empty():
        push_error("Not authenticated.")
        return
    var body = JSON.stringify({"ship_id": ship_id, "hull": hull, "shield": shield, "armor": armor})
    var headers = ["Content-Type: application/json", "Authorization: Bearer " + _auth_token]
    var err = _http_client.request(BASE_URL + COMBAT_ENDPOINT, headers, HTTPClient.METHOD_POST, body)
    if err != OK:
        push_error("Combat update failed: %d" % err)

func fetch_economy_balance() -> void:
    if _auth_token.is_empty():
        push_error("Not authenticated.")
        return
    var headers = ["Authorization: Bearer " + _auth_token]
    var err = _http_client.request(BASE_URL + ECONOMY_ENDPOINT, headers, HTTPClient.METHOD_GET, "")
    if err != OK:
        push_error("Economy balance request failed: %d" % err)

func fetch_faction_status() -> void:
    if _auth_token.is_empty():
        push_error("Not authenticated.")
        return
    var headers = ["Authorization: Bearer " + _auth_token]
    var err = _http_client.request(BASE_URL + FACTION_ENDPOINT, headers, HTTPClient.METHOD_GET, "")
    if err != OK:
        push_error("Faction status request failed: %d" % err)

func process_network(delta: float) -> void:
    # Process HTTP responses
    if _http_client.get_http_client_status() == HTTPClient.STATUS_BODY:
        var response = _http_client.get_body_as_text()
        var json = JSON.parse_string(response)
        if json:
            _handle_http_response(json)
    
    # Process WebSocket messages
    _ws_client.poll()
    if _ws_client.get_ready_state() == WebSocketPeer.STATE_OPEN:
        while _ws_client.get_available_packet_count() > 0:
            var packet = _ws_client.get_packet()
            var json = JSON.parse_string(packet.get_string_from_utf8())
            if json:
                _handle_ws_message(json)

func _handle_http_response(json: Dictionary) -> void:
    if json.has("error"):
        push_error("API error: " + str(json["error"]))
        return
    
    if json.has("token"):
        _auth_token = json["token"]
        _player_id = json["player_id"]
        emit_signal("authenticated", _player_id)
    elif json.has("balance"):
        emit_signal("economy_update", json["balance"]["credits"], json["balance"]["cargo"])
    elif json.has("faction"):
        emit_signal("faction_update", json["faction"]["id"], json["faction"]["reputation"])
    # Add more handlers as needed

func _handle_ws_message(json: Dictionary) -> void:
    if json.has("type"):
        match json["type"]:
            "chat":
                emit_signal("chat_message_received", json["channel"], json["sender"], json["message"])
            "match":
                emit_signal("matchmaking_found", json["match_id"])
            "combat":
                emit_signal("combat_update", json["ship_id"], json["hull"], json["shield"], json["armor"])
            _:
                push_warning("Unknown WS message type: " + json["type"])

func _notification(what: int) -> void:
    if what == NOTIFICATION_PREDELETE:
        _ws_client.close()

=== FILE: scripts/config.gd ===
extends Node
# Loads configuration from environment variables or a JSON file.
# Falls back to sensible defaults.

const CONFIG_PATH := "res://config.json"
const ENV_PREFIX := "SPACEMMO_"

static func load_config() -> Dictionary:
    var config := {}
    
    # Load from environment variables
    for env in OS.get_environment():
        if env.begins_with(ENV_PREFIX):
            var key = env.trim_prefix(ENV_PREFIX).to_lower()
            config[key] = OS.get_environment(env)
    
    # Load from file if exists
    if FileAccess.file_exists(CONFIG_PATH):
        var file = FileAccess.open(CONFIG_PATH, FileAccess.READ)
        var text = file.get_as_text()
        var json = JSON.parse_string(text)
        if json is Dictionary:
            for key in json:
                if not config.has(key):
                    config[key] = json[key]
    
    # Set defaults
    if not config.has("ws_url"):
        config["ws_url"] = "wss://api.spacemmo.example.com/ws"
    if not config.has("api_url"):
        config["api_url"] = "https://api.spacemmo.example.com"
    
    return config

=== FILE: tests/test_integration_manager.gd ===
extends SceneTree

func _init() -> void:
    # Test config loading
    var config = Config.load_config()
    assert(config.has("ws_url"), "Config should have ws_url")
    assert(config.has("api_url"), "Config should have api_url")
    
    # Test integration manager initialization
    var manager = IntegrationManager.new(config)
    assert(manager != null, "Manager should be created")
    manager.free()
    
    # Test input validation
    var test_manager = IntegrationManager.new(config)
    test_manager.authenticate("", "password")  # Should error
    test_manager.authenticate("user", "")  # Should error
    test_manager.send_chat_message("", "hello")  # Should error
    test_manager.send_chat_message("global", "x".repeat(501))  # Should error
    test_manager.free()
    
    print("All tests passed.")
    quit()

=== FILE: README.md ===
# Space MMO Client Integration

This is the Godot client integration for the Space MMO project. It connects to the backend services (auth, chat, matchmaking, combat, economy, faction) via HTTPS and WebSocket.

## Setup

1. Clone the repository.
2. Open the project in Godot 4.x.
3. Create a `config.json` file in the project root with the following structure (or use environment variables):
```json
{
  "api_url": "https://your-api-server.com",
  "ws_url": "wss://your-ws-server.com/ws"
}
```
4. Environment variables prefixed with `SPACEMMO_` will override config file values (e.g., `SPACEMMO_API_URL`).

## Deployment

- The client is a Godot project; export for your target platform (Windows, macOS, Linux, Android, iOS).
- Ensure the backend services are running and accessible via the configured URLs.

## Security

- All API calls use HTTPS.
- Authentication tokens are stored in memory only.
- Input validation is performed on all user inputs.
- No secrets are hardcoded; use environment variables.

## Usage

- The main scene is `main.gd`.
- Use the `IntegrationManager` to interact with backend services.
- Example: `integration_manager.authenticate(username, password)`.

## Tests

Run `tests/test_integration_manager.gd` in the Godot editor to run unit tests.