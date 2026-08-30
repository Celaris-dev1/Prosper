extends Node

# Configuration loaded from environment variables or a .env file
var config = {}

func _ready():
    load_config()

func load_config():
    # Load from environment variables
    config["SERVER_URL"] = OS.get_environment("SPACE_MMO_SERVER_URL") if OS.has_environment("SPACE_MMO_SERVER_URL") else "http://localhost:8080"
    config["AUTH_TOKEN"] = OS.get_environment("SPACE_MMO_AUTH_TOKEN") if OS.has_environment("SPACE_MMO_AUTH_TOKEN") else ""
    config["DB_HOST"] = OS.get_environment("SPACE_MMO_DB_HOST") if OS.has_environment("SPACE_MMO_DB_HOST") else "localhost"
    config["DB_PORT"] = OS.get_environment("SPACE_MMO_DB_PORT") if OS.has_environment("SPACE_MMO_DB_PORT") else "5432"
    config["DB_USER"] = OS.get_environment("SPACE_MMO_DB_USER") if OS.has_environment("SPACE_MMO_DB_USER") else "postgres"
    config["DB_PASSWORD"] = OS.get_environment("SPACE_MMO_DB_PASSWORD") if OS.has_environment("SPACE_MMO_DB_PASSWORD") else ""
    config["DB_NAME"] = OS.get_environment("SPACE_MMO_DB_NAME") if OS.has_environment("SPACE_MMO_DB_NAME") else "space_mmo"
    # Add more as needed

func get(key: String):
    return config.get(key, null)