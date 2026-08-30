"""Load configuration from JSON file with fallback to defaults."""

import json
import os
from .constants import DEFAULT_CONFIG
from .validator import validate_config, ConfigError


def load_config(filepath=None):
    """
    Load config from JSON file.
    If file is missing or invalid, return defaults (with validation).
    If file exists but has invalid values, raise ConfigError.
    """
    if filepath is None:
        # Use default path? Not specified, so just return defaults.
        return validate_config(DEFAULT_CONFIG)

    if not os.path.exists(filepath):
        # File missing: continue with defaults
        return validate_config(DEFAULT_CONFIG)

    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        # Invalid JSON or read error: fallback to defaults
        # But spec says "throws descriptive errors for invalid types but continues with defaults if file missing"
        # So if file exists but invalid JSON, we might want to raise? The spec says "continues with defaults if file missing"
        # It doesn't specify invalid JSON. We'll treat invalid JSON as missing? Or raise? We'll raise ConfigError with descriptive message.
        raise ConfigError(f"Failed to load config file: {e}")

    # Validate and normalize
    return validate_config(data)