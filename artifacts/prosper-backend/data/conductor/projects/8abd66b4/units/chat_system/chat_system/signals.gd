# signals.gd
class_name ChatSignals
signal message_received(sender_id: int, channel: String, text: String)
signal message_sent(channel: String, text: String)
signal rate_limited(player_id: int, wait_time: float)
signal profanity_detected(player_id: int, text: String)
signal chat_error(error_code: int, message: String)