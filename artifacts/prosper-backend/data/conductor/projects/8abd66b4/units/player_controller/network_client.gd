class_name NetworkClient
extends Node

var socket: WebSocketPeer = WebSocketPeer.new()
var is_connected: bool = false

func connect_to_server(url: String) -> void:
    var err = socket.connect_to_url(url)
    if err != OK:
        push_error("Failed to connect: ", err)

func _process(_delta: float) -> void:
    socket.poll()
    var state = socket.get_ready_state()
    if state == WebSocketPeer.STATE_OPEN:
        is_connected = true
        # Receive messages
        while socket.get_available_packet_count() > 0:
            var packet = socket.get_packet()
            handle_message(packet.get_string_from_utf8())
    elif state == WebSocketPeer.STATE_CLOSED:
        is_connected = false

func send_input(input_data: Dictionary) -> void:
    if is_connected:
        socket.send_text(JSON.stringify(input_data))

func handle_message(message: String) -> void:
    # Parse and apply server state
    pass