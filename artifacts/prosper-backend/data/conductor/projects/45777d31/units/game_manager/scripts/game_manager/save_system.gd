extends RefCounted

class_name SaveSystem

const SAVE_FILE_PATH = "user://game_data.save"
# WARNING: For a client-side game, this key is present in the binary and can be reverse-engineered.
# For stronger security, consider obfuscation, deriving from unique device IDs, or using OS-level secure storage.
const ENCRYPTION_KEY_STRING = "CrystalCavernsSecretKey12345"
const IV_SIZE = 16 # AES block size is 16 bytes for IV

var crypto: Crypto = Crypto.new()
var crypto_key: CryptoKey = CryptoKey.new()

# Data structure for high scores: [{ "name": "AAA", "score": 100 }]
var _high_scores: Array[Dictionary] = []

func _init():
	# Initialize the encryption key from the string.
	# In a production game, this key should be managed more securely.
	crypto_key.set_key_from_string(ENCRYPTION_KEY_STRING)
	_load_game_data()

func _load_game_data() -> void:
	if not FileAccess.file_exists(SAVE_FILE_PATH):
		print("Save file does not exist. Initializing empty high scores.")
		_high_scores = []
		return

	var file = FileAccess.open(SAVE_FILE_PATH, FileAccess.READ)
	if file == null:
		print("Failed to open save file for reading: %s" % FileAccess.get_open_error())
		_high_scores = []
		return

	var encrypted_data_with_iv: PackedByteArray = file.get_buffer(file.get_length())
	file.close()

	if encrypted_data_with_iv.size() < IV_SIZE:
		print("Save file corrupted: too short. Resetting save data.")
		_high_scores = []
		_save_game_data() # Overwrite with empty data
		return

	var iv = encrypted_data_with_iv.slice(0, IV_SIZE)
	var encrypted_data = encrypted_data_with_iv.slice(IV_SIZE, encrypted_data_with_iv.size())

	var decrypted_bytes: PackedByteArray
	var json_string: String

	# Attempt decryption. Godot's AES_ECB with IV likely implies a stream cipher mode like CTR.
	decrypted_bytes = crypto.decrypt_aes_ecb(encrypted_data, crypto_key.get_key(), iv)

	if decrypted_bytes.size() == 0:
		print("Failed to decrypt save data. Save file might be corrupted or key/IV mismatch. Resetting.")
		_high_scores = []
		_save_game_data()
		return

	json_string = decrypted_bytes.get_string_from_utf8()

	# Parse JSON and validate data integrity
	var json_result = JSON.parse_string(json_string)
	if json_result is Array:
		var parsed_scores: Array[Dictionary] = []
		for entry in json_result:
			if entry is Dictionary and entry.has("name") and entry.has("score"):
				var name: String = str(entry["name"])
				var score: int = int(entry["score"])
				parsed_scores.append({"name": name, "score": score})
		_high_scores = parsed_scores
	else:
		print("Save file contains invalid data. Resetting.")
		_high_scores = []
		_save_game_data()

func _save_game_data() -> void:
	var json_string = JSON.stringify(_high_scores)
	var data_bytes = json_string.to_utf8()
	var iv = crypto.generate_random_bytes(IV_SIZE)
	var encrypted_data = crypto.encrypt_aes_ecb(data_bytes, crypto_key.get_key(), iv)
	var file = FileAccess.open(SAVE_FILE_PATH, FileAccess.WRITE)
	if file == null:
		print("Failed to open save file for writing: %s" % FileAccess.get_open_error())
		return
	file.store_buffer(iv)
	file.store_buffer(encrypted_data)
	file.close()

func get_high_scores() -> Array[Dictionary]:
	return _high_scores

func add_high_score(name: String, score: int) -> void:
	_high_scores.append({"name": name, "score": score})
	_high_scores.sort_custom(func(a, b): return a["score"] > b["score"])
	if _high_scores.size() > 10:
		_high_scores.resize(10)
	_save_game_data()