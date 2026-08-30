"""
Utility helpers for configuration handling.
"""


def parse_color(color):
    """
    Parse a color string (e.g. '#rrggbb') or a 3-tuple of ints into a
    normalized (r, g, b) tuple. Raises ValueError or TypeError on invalid input.
    """
    if isinstance(color, (tuple, list)):
        if len(color) != 3:
            raise ValueError("Color tuple must have 3 elements")
        r, g, b = color
        if not all(isinstance(c, int) and 0 <= c <= 255 for c in (r, g, b)):
            raise ValueError("Color tuple values must be integers between 0 and 255")
        return (r, g, b)

    if isinstance(color, str):
        if not color.startswith("#"):
            raise ValueError("Color string must start with '#'")
        hex_str = color[1:]
        if len(hex_str) != 6:
            raise ValueError("Color string must be 6 hex digits")
        try:
            r = int(hex_str[0:2], 16)
            g = int(hex_str[2:4], 16)
            b = int(hex_str[4:6], 16)
        except ValueError:
            raise ValueError("Invalid hex color string")
        return (r, g, b)

    raise TypeError("Color must be a string or tuple")


def clamp(value: float, min_value: float, max_value: float) -> float:
    """Clamp a value between min_value and max_value."""
    return max(min_value, min(value, max_value))