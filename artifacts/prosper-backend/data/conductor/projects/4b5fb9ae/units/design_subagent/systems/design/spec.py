"""
Complete game design specification for Flappy Orbit.
Aggregates tuning, assets, and levels into a single source of truth.
"""

from .tuning import TUNING, validate_tuning
from .assets import ASSETS, validate_assets
from .levels import LEVELS, validate_levels

SPEC = {
    "title": "Flappy Orbit",
    "version": "1.0.0",
    "genre": "arcade",
    "description": (
        "A single-player arcade game. The player taps to make a satellite "
        "flap through incoming asteroids, avoiding collision to score points "
        "with a restart option on game over. Simple physics and increasing "
        "difficulty."
    ),
    "tuning": TUNING,
    "assets": ASSETS,
    "levels": LEVELS,
}

def get_design_spec():
    """Return the full design specification."""
    return SPEC

def validate_spec(spec=None):
    """Run all validators and return a list of errors."""
    spec = spec or SPEC
    errors = []
    errors.extend(validate_tuning(spec.get("tuning")))
    errors.extend(validate_assets(spec.get("assets")))
    errors.extend(validate_levels(spec.get("levels")))
    return errors

if __name__ == "__main__":
    errs = validate_spec()
    if errs:
        print("Validation errors:")
        for e in errs:
            print(f"  - {e}")
    else:
        print("Design spec is valid.")