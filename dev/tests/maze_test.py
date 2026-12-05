"""Logic tests: run WITHOUT Panda3D.   python -m unittest discover -s dev/tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import config
from core.collision import any_blocked
from dev.stubs import FakeState
from levels.maze import CELL, LAYOUT_PATH, MazeLevel
from levels.maze_grid import load_layout, parse_layout

SAMPLE = """\
#########
#S..#...#
###.#.#.#
#...#.#.#
#.###.#.#
#.....#E#
#########
"""


class GridTests(unittest.TestCase):
    def test_gdd_sample_parses_and_is_solvable(self):
        g = parse_layout(SAMPLE)
        self.assertEqual((g.start, g.exit), ((1, 1), (5, 7)))
        self.assertTrue(g.is_solvable())

    def test_unreachable_exit_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_layout("#####\n#S#E#\n#####\n")

    def test_bad_layouts_are_rejected(self):
        for bad in ("", "#S.\n#E\n", "#S?E#\n", "#SSE#\n", "#S..#\n"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                parse_layout(bad)

    def test_shipped_layout_is_15x15_and_solvable(self):
        g = load_layout(LAYOUT_PATH)
        self.assertEqual((g.width, g.height), (15, 15))
        self.assertTrue(g.is_solvable())
        for i in range(15):                                   # closed border
            self.assertTrue(g.is_wall(i, 0) and g.is_wall(i, 14))
            self.assertTrue(g.is_wall(0, i) and g.is_wall(14, i))

    def test_wall_rectangles_cover_every_wall_cell_exactly_once(self):
        for text in (SAMPLE, open(LAYOUT_PATH).read()):
            g = parse_layout(text)
            seen = {}
            for r0, r1, c0, c1 in g.wall_rectangles():
                for r in range(r0, r1 + 1):
                    for c in range(c0, c1 + 1):
                        seen[(r, c)] = seen.get((r, c), 0) + 1
            walls = {(r, c) for r in range(g.height) for c in range(g.width) if g.is_wall(r, c)}
            self.assertEqual(set(seen), walls)
            self.assertTrue(all(n == 1 for n in seen.values()))
            self.assertLess(len(g.wall_rectangles()), len(walls))


class LevelTests(unittest.TestCase):
    def setUp(self):
        self.level = MazeLevel()
        self.level.build_logic()
        self.r = config.PLAYER_RADIUS

    def test_spawn_is_free_and_faces_an_open_cell(self):
        x, y, _ = self.level.spawn
        self.assertFalse(any_blocked(self.level.colliders, x, y, self.r))
        self.assertEqual(self.level.spawn_heading, 270.0)     # east is open from S

    def test_map_top_is_north(self):
        # S is in row 1 (near the top of the file) so it must have a LARGE y
        _, y, _ = self.level.spawn
        self.assertEqual(y, (15 - 1) * CELL - CELL / 2.0)

    def test_colliders_block_walls_not_corridors(self):
        L = self.level
        wx, wy, _ = L.cell_center(0, 0)                        # border wall cell
        self.assertTrue(any_blocked(L.colliders, wx, wy, self.r))
        for r in range(L.grid.height):
            for c in range(L.grid.width):
                cx, cy, _ = L.cell_center(r, c)