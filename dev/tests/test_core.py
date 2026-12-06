"""Tests for the parts of core/ that do not need OpenGL.

Run from the project folder:   python -m unittest discover -s dev/tests -t .
"""
import math
import unittest

from core.camera import Camera
from core.collision import blocked, move_with_collision
from core.player import Player
from core.level_manager import LevelManager
from core.input import Input


class CollisionTests(unittest.TestCase):
    wall = [(-1.0, -1.0, 1.0, 1.0)]

    def test_inside_is_blocked(self):
        self.assertTrue(blocked(0.0, 0.0, self.wall))

    def test_far_is_free(self):
        self.assertFalse(blocked(5.0, 5.0, self.wall))

    def test_keeps_gap_from_wall(self):
        self.assertTrue(blocked(1.1, 0.0, self.wall))   # inside the 0.3 m radius
        self.assertFalse(blocked(1.4, 0.0, self.wall))

    def test_slides_along_wall(self):
        # walking diagonally into the wall's +X side: Z still moves
        x, z = move_with_collision(1.35, 0.0, -0.2, 0.2, self.wall)
        self.assertAlmostEqual(x, 1.35)
        self.assertAlmostEqual(z, 0.2)


class CameraTests(unittest.TestCase):
    def test_default_looks_toward_minus_z(self):
        d = Camera().view_direction()
        self.assertAlmostEqual(d[0], 0.0)
        self.assertAlmostEqual(d[2], -1.0)

    def test_turn_right_looks_toward_plus_x(self):
        cam = Camera()
        cam.yaw = 90.0
        d = cam.view_direction()
        self.assertAlmostEqual(d[0], 1.0)

    def test_pitch_is_clamped(self):
        cam = Camera()
        cam.rotate(0, -100000)
        self.assertLessEqual(cam.pitch, 89.0)

    def test_direction_is_unit_length(self):
        cam = Camera()
        cam.rotate(37, -21)
        self.assertAlmostEqual(math.sqrt(sum(c * c for c in cam.view_direction())), 1.0)


class PlayerTests(unittest.TestCase):
    def test_w_moves_forward(self):
        cam = Camera((0.0, 1.6, 0.0))
        Player(cam).update(1.0, {"w"}, [])
        self.assertAlmostEqual(cam.position[2], -3.0)  # WALK_SPEED = 3 m/s

    def test_diagonal_is_not_faster(self):
        cam = Camera((0.0, 1.6, 0.0))
        Player(cam).update(1.0, {"w", "d"}, [])
        dist = math.hypot(cam.position[0], cam.position[2])
        self.assertAlmostEqual(dist, 3.0)

    def test_wall_stops_player(self):
        cam = Camera((0.0, 1.6, 0.0))
        player = Player(cam)
        for _ in range(60):  # 3 seconds at 20 fps, like the real game (dt is capped at 0.05)
            player.update(0.05, {"w"}, [(-5, -2, 5, -1)])
        self.assertGreater(cam.position[2], -1.0)

    def test_height_stays_at_eye_level(self):
        cam = Camera((0.0, 5.0, 0.0))
        Player(cam).update(0.1, {"w"}, [])
        self.assertAlmostEqual(cam.position[1], 1.6)


class _FakeLevel:
    spawn = (1.0, 1.6, 2.0)
    loaded = 0

    def load(self):
        _FakeLevel.loaded += 1


class LevelManagerTests(unittest.TestCase):
    def test_load_places_player_at_spawn(self):
        cam = Camera()
        mgr = LevelManager([_FakeLevel], Player(cam))
        mgr.load_current()
        self.assertEqual(tuple(cam.position), (1.0, 1.6, 2.0))

    def test_next_on_last_level_returns_false(self):
        mgr = LevelManager([_FakeLevel], Player(Camera()))
        mgr.load_current()
        self.assertFalse(mgr.next())

    def test_next_loads_following_level(self):
        mgr = LevelManager([_FakeLevel, _FakeLevel], Player(Camera()))
        mgr.load_current()
        self.assertTrue(mgr.next())
        self.assertEqual(mgr.index, 1)


class InputTests(unittest.TestCase):
    def test_keys_are_lowercase(self):
        inp = Input()
        inp.key_down(b"W")
        self.assertIn("w", inp.keys)
        inp.key_up(b"w")
        self.assertNotIn("w", inp.keys)

    def test_mouse_delta_accumulates_and_resets(self):
        inp = Input()
        self.assertTrue(inp.mouse_moved(110, 205, 100, 200))
        self.assertTrue(inp.mouse_moved(103, 200, 100, 200))
        self.assertEqual(inp.consume_mouse(), (13, 5))
        self.assertEqual(inp.consume_mouse(), (0, 0))

    def test_warp_event_is_ignored(self):
        self.assertFalse(Input().mouse_moved(100, 200, 100, 200))


if __name__ == "__main__":
    unittest.main()
