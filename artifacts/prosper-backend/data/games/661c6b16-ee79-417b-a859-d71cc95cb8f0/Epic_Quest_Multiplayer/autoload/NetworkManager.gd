extends Node

signal session_started
signal session_ended

var host_address: String = "127.0.0.1"
var port: int = 7777

func start_session(host: bool) -> void:
	if host:
		Network.create_server(port)
		session_started.emit()
	else:
		Network.connect_to_server(host_address, port)
		session_started.emit()

func end_session() -> void:
	Network.disconnect_from_network()
	session_ended.emit()

@rpc("any_peer", "call_remote")
func request_join_session() -> void:
	if Network.is_host:
		pass # Logic to allow join