"""
Wall collision detection for the snake game.
"""


def check_wall_collision(head, grid_width, grid_height):
    """
    Check if the head is outside the grid boundaries.

    Args:
        head (tuple): (x, y) coordinates of the head.
        grid_width (int): Width of the grid (positive integer).
        grid_height (int): Height of the grid (positive integer).

    Returns:
        bool: True if head is out of bounds, False otherwise.
    """
    x, y = head
    return x < 0 or x >= grid_width or y < 0 or y >= grid_height