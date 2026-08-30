"""Configuration for Chat System."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment."""

    jwt_secret: str
    jwt_algorithm: str = "HS256"
    max_message_length: int = 500
    global_history_size: int = 100
    zone_history_size: int = 50
    party_history_size: int = 50
    rate_limit_messages_per_second: int = 5
    rate_limit_burst: int = 10
    profanity_word_list: tuple = ("badword1", "badword2", "badword3")  # Replace with real list


def load_settings() -> Settings:
    """Load settings from environment variables with defaults."""
    return Settings(
        jwt_secret=os.getenv("JWT_SECRET", "change-me-in-production"),
        jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
        max_message_length=int(os.getenv("MAX_MESSAGE_LENGTH", "500")),
        global_history_size=int(os.getenv("GLOBAL_HISTORY_SIZE", "100")),
        zone_history_size=int(os.getenv("ZONE_HISTORY_SIZE", "50")),
        party_history_size=int(os.getenv("PARTY_HISTORY_SIZE", "50")),
        rate_limit_messages_per_second=int(os.getenv("RATE_LIMIT_MSG_PER_SEC", "5")),
        rate_limit_burst=int(os.getenv("RATE_LIMIT_BURST", "10")),
        profanity_word_list=tuple(os.getenv("PROFANITY_WORDS", "badword1,badword2,badword3").split(",")),
    )