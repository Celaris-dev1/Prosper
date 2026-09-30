extends Node
# Drives the generated Godot clients (api.gd, realtime.gd) against a live backend and prints
# GD_CLIENT PASS or GD_CLIENT FAIL [...]. BACKEND_PORT comes from the environment.

var fails: Array = []
var got_hello: bool = false
var got_state: bool = false


func check(cond: bool, what: String) -> void:
	if not cond:
		fails.append(what)


func _on_hello(_d: Dictionary) -> void:
	got_hello = true


func _on_state(d: Dictionary) -> void:
	if int(d.get("tick", 0)) > 0:
		got_state = true


func _wait_for(flag: String, ms: int) -> void:
	var t0: int = Time.get_ticks_msec()
	while not bool(get(flag)) and Time.get_ticks_msec() - t0 < ms:
		await get_tree().process_frame


func _ready() -> void:
	Api.base_url = "http://127.0.0.1:" + OS.get_environment("BACKEND_PORT")
	var uname: String = "gd_%d" % (randi() % 1000000)
	var r: Dictionary = await Api.post_auth_register({"username": uname, "password": "password123"})
	check(r.ok and Api.token != "", "register stores the token")
	var me: Dictionary = await Api.get_me()
	check(me.ok and int(me.data["credits"]) == 1000, "me has 1000 credits")
	var o: Dictionary = await Api.post_market_orders({"side": "sell", "item": "ore", "qty": 5, "price": 7})
	check(o.ok and o.data["order"]["status"] == "open", "order is open")
	var book: Dictionary = await Api.get_market_orders({"item": "ore", "side": "sell"})
	check(book.ok and (book.data["orders"] as Array).size() >= 1, "the book holds the order")
	var c: Dictionary = await Api.post_market_orders_cancel(o.data["order"]["id"])
	check(c.ok and c.data["order"]["status"] == "cancelled", "cancel works")
	var bad: Dictionary = await Api.post_market_orders({"side": "buy", "item": "ore", "qty": 100000, "price": 1000000})
	check(not bad.ok and bad.status == 400, "overspend is rejected with 400")
	var lb: Dictionary = await Api.post_leaderboard("arena", {"score": 10})
	check(lb.ok and int(lb.data["best"]) == 10, "leaderboard keeps the score")

	Realtime.hello_received.connect(_on_hello)
	Realtime.state_received.connect(_on_state)
	Realtime.connect_to(Api.base_url, Api.token)
	await _wait_for("got_hello", 5000)
	check(got_hello, "websocket hello")
	Realtime.send_join_room("arena1")
	Realtime.send_input(1.0, 0.0)
	await _wait_for("got_state", 5000)
	check(got_state, "websocket state ticks")
	Realtime.close_connection()
	print("GD_CLIENT " + ("PASS" if fails.is_empty() else "FAIL " + str(fails)))
	get_tree().quit(0 if fails.is_empty() else 1)
