extends Node

signal connected_to_server
signal disconnected_from_server
signal server_joined(server_ip: String)
signal client_joined(client_id: int)
signal client_left(client_id: int)

var multiplayer: MultiplayerPeer = null
var is_host: bool = false
var server_ip: String = ""

func _ready() -> void:
	multiplayer.multiplayer_peer = ENetMultiplayerPeer.new()
	multiplayer.multiplayer_peer.connected_to_server.connect(_on_connected_to_server)
	multiplayer.multiplayer_peer.connection_failed.connect(_on_connection_failed)
	multiplayer.multiplayer_peer.server_disconnected.connect(_on_server_disconnected)
	multiplayer.peer_connected.connect(_on_peer_connected)
	multiplayer.peer_disconnected.connect(_on_peer_disconnected)

func connect_to_server(ip: String, port: int = 7777) -> void:
	server_ip = ip
	var peer = ENetMultiplayerPeer.new()
	var error = peer.create_client(ip, port)
	if error != OK:
		push_error("Failed to create client peer.")
		return
	multiplayer.multiplayer_peer = peer

func create_server(port: int = 7777) -> void:
	is_host = true
	var peer = ENetMultiplayerPeer.new()
	var error = peer.create_server(port)
	if error != OK:
		push_error("Failed to create server peer.")
		return
	multiplayer.multiplayer_peer = peer

func disconnect_from_network() -> void:
	if multiplayer.multiplayer_peer:
		multiplayer.multiplayer_peer.close()
		multiplayer.multiplayer_peer = null
	disconnected_from_server.emit()

func _on_connected_to_server() -> void:
	connected_to_server.emit()
	is_host = false

func _on_connection_failed() -> void:
	push_error("Connection failed.")

func _on_server_disconnected() -> void:
	disconnected_from_server.emit()

func _on_peer_connected(id: int) -> void:
	client_joined.emit(id)

func _on_peer_disconnected(id: int) -> void:
	client_left.emit(id)