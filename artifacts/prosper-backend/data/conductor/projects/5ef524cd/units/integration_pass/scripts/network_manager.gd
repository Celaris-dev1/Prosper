extends Node

# Manages network connections to the server
var http_client: HTTPRequest
var rate_limit_tokens = 10
var rate_limit_refill_time = 1.0
var last_refill = 0.0

func _ready():
    http_client = HTTPRequest.new()
    add_child(http_client)

func _process(delta):
    # Refill rate limit tokens over time
    last_refill += delta
    if last_refill >= rate_limit_refill_time:
        rate_limit_tokens = min(rate_limit_tokens + 1, 10)
        last_refill = 0.0

func _can_send_request() -> bool:
    if rate_limit_tokens > 0:
        rate_limit_tokens -= 1
        return true
    return false

func send_request(path: String, method: String = "GET", body: String = "", headers: Dictionary = {}) -> Dictionary:
    if not _can_send_request():
        return {"error": "Rate limit exceeded"}
    # Build URL
    var url = Config.get("SERVER_URL") + path
    # Add auth header if token exists
    if Config.get("AUTH_TOKEN") != "":
        headers["Authorization"] = "Bearer " + Config.get("AUTH_TOKEN")
    # Add content-type if body
    if body != "":
        headers["Content-Type"] = "application/json"
    # Convert headers to array
    var header_array = []
    for key in headers:
        header_array.append(key + ": " + headers[key])
    # Send request
    var error = http_client.request(url, header_array, method, body)
    if error != OK:
        return {"error": "Request failed"}
    # Wait for response (blocking for simplicity; in real game use async)
    var response = http_client.get_body_as_text()
    var response_code = http_client.get_response_code()
    return {"code": response_code, "body": response}

func get(path: String) -> Dictionary:
    return send_request(path, "GET")

func post(path: String, body: String) -> Dictionary:
    return send_request(path, "POST", body)

func put(path: String, body: String) -> Dictionary:
    return send_request(path, "PUT", body)

func delete(path: String) -> Dictionary:
    return send_request(path, "DELETE")