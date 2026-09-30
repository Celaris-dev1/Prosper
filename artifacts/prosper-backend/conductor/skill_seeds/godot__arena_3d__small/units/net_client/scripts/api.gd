# GENERATED from schema/api.json by tools/gen_clients.js. Do not edit by hand.
extends Node
# Autoload "Api": HTTP client for the backend. Every call returns {ok: bool, status: int, data: Variant}.
# One HTTPRequest per call, freed afterwards, so concurrent calls never share a request.

var token: String = ""
var base_url: String = ""


func _ready() -> void:
	if base_url == "":
		base_url = _default_base()


# In a web export the page, /api and /ws share an origin. In the editor fall back to localhost.
func _default_base() -> String:
	if OS.has_feature("web"):
		var origin: Variant = JavaScriptBridge.eval("window.location.origin")
		if origin is String and origin != "":
			return origin
	return "http://localhost:3000"


func _call(method: String, path: String, body: Dictionary = {}, query: Dictionary = {}) -> Dictionary:
	if base_url == "":
		base_url = _default_base()
	var http := HTTPRequest.new()
	add_child(http)
	var headers := PackedStringArray(["Content-Type: application/json"])
	if token != "":
		headers.append("Authorization: Bearer " + token)
	var url: String = base_url + path
	if not query.is_empty():
		var parts: PackedStringArray = []
		for k in query:
			parts.append(String(k).uri_encode() + "=" + String(str(query[k])).uri_encode())
		url += "?" + "&".join(parts)
	var verb: int = HTTPClient.METHOD_POST if method == "POST" else HTTPClient.METHOD_GET
	var err: int = http.request(url, headers, verb, JSON.stringify(body) if method == "POST" else "")
	if err != OK:
		http.queue_free()
		return {"ok": false, "status": 0, "data": {"error": {"message": "request failed to start (%d)" % err}}}
	var res: Array = await http.request_completed
	http.queue_free()
	var parsed: Variant = JSON.parse_string((res[3] as PackedByteArray).get_string_from_utf8())
	var status: int = res[1]
	return {"ok": status >= 200 and status < 300 and res[0] == HTTPRequest.RESULT_SUCCESS, "status": status,
		"data": parsed if parsed != null else {}}


## Create an account and receive a token.
func post_auth_register(body: Dictionary) -> Dictionary:
	var out: Dictionary = await _call("POST", "/api/auth/register", body)
	if out.ok and out.data is Dictionary and out.data.has("token"):
		token = out.data["token"]
	return out

## Exchange credentials for a token.
func post_auth_login(body: Dictionary) -> Dictionary:
	var out: Dictionary = await _call("POST", "/api/auth/login", body)
	if out.ok and out.data is Dictionary and out.data.has("token"):
		token = out.data["token"]
	return out

## The signed-in player: profile, wallet, inventory and guild.
func get_me() -> Dictionary:
	return await _call("GET", "/api/me")

## Open orders for an item, best price first.
func get_market_orders(query: Dictionary) -> Dictionary:
	return await _call("GET", "/api/market/orders", {}, query)

## Your own orders, newest first.
func get_market_mine() -> Dictionary:
	return await _call("GET", "/api/market/mine")

## Place a limit order. Buys escrow credits, sells escrow items; it matches immediately when it crosses.
func post_market_orders(body: Dictionary) -> Dictionary:
	return await _call("POST", "/api/market/orders", body)

## Cancel an open order and get the escrow back.
func post_market_orders_cancel(id: Variant) -> Dictionary:
	return await _call("POST", "/api/market/orders/" + str(id) + "/cancel")

## Last price, 24h volume, best bid and ask.
func get_market_stats(query: Dictionary) -> Dictionary:
	return await _call("GET", "/api/market/stats", {}, query)

## Recent trades for an item.
func get_market_history(query: Dictionary) -> Dictionary:
	return await _call("GET", "/api/market/history", {}, query)

## Submit a score. Only a personal best is kept. Scores are capped server-side.
func post_leaderboard(board: Variant, body: Dictionary) -> Dictionary:
	return await _call("POST", "/api/leaderboard/" + str(board) + "", body)

## Top 50 scores on a board.
func get_leaderboard(board: Variant) -> Dictionary:
	return await _call("GET", "/api/leaderboard/" + str(board))

## All guilds with member counts.
func get_guilds() -> Dictionary:
	return await _call("GET", "/api/guilds")

## Found a guild and become its owner.
func post_guilds(body: Dictionary) -> Dictionary:
	return await _call("POST", "/api/guilds", body)

## Join a guild.
func post_guilds_join(id: Variant) -> Dictionary:
	return await _call("POST", "/api/guilds/" + str(id) + "/join")

## Leave your guild. An owner passes ownership to the longest-standing member, or the guild is deleted when empty.
func post_guilds_leave() -> Dictionary:
	return await _call("POST", "/api/guilds/leave")

## Liveness probe.
func get_health() -> Dictionary:
	return await _call("GET", "/api/health")
