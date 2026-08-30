"""
Unit tests for the collision detection system.
"""

import unittest
import sys
import os

# Ensure the package is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from collision_system import detect_collision


class TestWallCollision(unittest.TestCase):
    def test_out_of_bounds_left(self):
        head = (-1, 5)
        body = [(0, 5), (1, 5)]
        self.assertEqual(detect_collision(head, body, 10, 10), "wall")

    def test_out_of_bounds_right(self):
        head = (10, 5)
        body = [(9, 5), (8, 5)]
        self.assertEqual(detect_collision(head, body, 10, 10), "wall")

    def test_out_of_bounds_top(self):
        head = (5, -1)
        body = [(5, 0), (5, 1)]
        self.assertEqual(detect_collision(head, body, 10, 10), "wall")

    def test_out_of_bounds_bottom(self):
        head = (5, 10)
        body = [(5, 9), (5, 8)]
        self.assertEqual(detect_collision(head, body, 10, 10), "wall")

    def test_boundary_inside(self):
        head = (0, 0)
        body = [(1, 0), (2, 0)]
        self.assertIsNone(detect_collision(head, body, 10, 10))


class TestSelfCollision(unittest.TestCase):
    def test_head_overlaps_tail(self):
        head = (3, 3)
        body = [(3, 3), (2, 3), (2, 2), (3, 2), (3, 3)]
        self.assertEqual(detect_collision(head, body, 10, 10), "self")

    def test_no_self_collision(self):
        head = (0, 0)
        body = [(0, 0), (1, 0), (2, 0)]
        self.assertIsNone(detect_collision(head, body, 10, 10))


class TestNoCollision(unittest.TestCase):
    def test_no_collision(self):
        head = (5, 5)
        body = [(5, 5), (4, 5), (3, 5)]
        self.assertIsNone(detect_collision(head, body, 10, 10))


class TestInputValidation(unittest.TestCase):
    def test_invalid_head_type(self):
        with self.assertRaises(ValueError):
            detect_collision("bad", [(0, 0)], 10, 10)

    def test_invalid_head_length(self):
        with self.assertRaises(ValueError):
            detect_collision((1,), [(0, 0)], 10, 10)

    def test_invalid_head_coordinate_type(self):
        with self.assertRaises(ValueError):
            detect_collision((1.5, 2), [(0, 0)], 10, 10)

    def test_invalid_grid_dimension(self):
        with self.assertRaises(ValueError):
            detect_collision((0, 0), [(0, 0)], 0, 10)

    def test_invalid_body_type(self):
        with self.assertRaises(ValueError):
            detect_collision((0, 0), "notalist", 10, 10)

    def test_invalid_body_segment(self):
        with self.assertRaises(ValueError):
            detect_collision((0, 0), [(0, 0), (1,)], 10, 10)


if __name__ == "__main__":
    unittest.main()