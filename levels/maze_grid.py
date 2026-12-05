
"""Pure-Python maze data: parsing, queries and BFS.
No Panda3D dependency.
"""

from collections import deque
from pathlib import Path


class MazeGrid:
    def __init__(self, rows, start, exit_):
        self.rows = rows
        self.height = len(rows)
        self.width = len(rows[0])
        self.start = start
        self.exit = exit_

    def in_bounds(self, r, c):
        return 0 <= r < self.height and 0 <= c < self.width

    def is_wall(self, r, c):
        return not self.in_bounds(r, c) or self.rows[r][c] == "#"

    def open_neighbors(self, r, c):
        for dr, dc in ((-1, 0), (0, 1), (1, 0), (0, -1)):
            if not self.is_wall(r + dr, c + dc):
                yield (r + dr, c + dc)

    def find_path(self, a=None, b=None):
        """Return shortest path from a to b, or None."""
        a = self.start if a is None else a
        b = self.exit if b is None else b

        prev = {a: None}
        queue = deque([a])

        while queue:
            cell = queue.popleft()

            if cell == b:
                path = []
                while cell is not None:
                    path.append(cell)
                    cell = prev[cell]
                return path[::-1]

            for nxt in self.open_neighbors(*cell):
                if nxt not in prev:
                    prev[nxt] = cell
                    queue.append(nxt)

        return None

    def is_solvable(self):
        return self.find_path() is not None

    def wall_rectangles(self):
        """Merge wall cells into rectangles."""
        rects = []
        active = {}

        for r in range(self.height + 1):
            runs = set()
            c = 0

            while r < self.height and c < self.width:
                if self.rows[r][c] == "#":
                    start = c

                    while (
                        c + 1 < self.width
                        and self.rows[r][c + 1] == "#"
                    ):
                        c += 1

                    runs.add((start, c))

                c += 1

            for key in list(active):
                if key not in runs:
                    rects.append(
                        (active.pop(key), r - 1, key[0], key[1])
                    )

            for key in runs:
                active.setdefault(key, r)

        return rects


def parse_layout(text):
    """Parse and validate maze text."""
    lines = [line.strip() for line in text.splitlines()]

    rows = [
        line for line in lines
        if line and not line.startswith(";")
    ]

    if not rows:
        raise ValueError("Maze layout is empty.")

    width = len(rows[0])

    if width == 0:
        raise ValueError("Maze rows cannot be empty.")

    for row in rows:
        if len(row) != width:
            raise ValueError("Maze rows must have equal lengths.")

    allowed = {"#", ".", "S", "E"}

    for row in rows:
        for char in row:
            if char not in allowed:
                raise ValueError(f"Invalid maze character: {char}")

    starts = [
        (r, c)
        for r, row in enumerate(rows)
        for c, char in enumerate(row)
        if char == "S"
    ]

    exits = [
        (r, c)
        for r, row in enumerate(rows)
        for c, char in enumerate(row)
        if char == "E"
    ]

    if len(starts) != 1:
        raise ValueError("Maze must contain exactly one S.")

    if len(exits) != 1:
        raise ValueError("Maze must contain exactly one E.")

    grid = MazeGrid(rows, starts[0], exits[0])

    if not grid.is_solvable():
        raise ValueError("Maze exit is unreachable.")

    return grid


def load_layout(path):
    """Read a maze layout file and parse it."""
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"Maze file not found: {path}")

    return parse_layout(path.read_text(encoding="utf-8"))
