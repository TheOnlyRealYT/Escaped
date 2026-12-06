from pathlib import Path
class MazeGrid:
    """
    Reads a text maze:
      1 = wall
      0 = walkable floor
      S = player start
      E = exit

    Rows map to world Z; columns map to world X.
    """

    WALL = "1"
    FLOOR_CHARS = {"0", "S", "E"}

    def __init__(self, layout_path, cell_size=2.0):
        self.layout_path = Path(layout_path)
        self.cell_size = float(cell_size)
        self.rows = []
        self.start = None
        self.exit = None
        self.load()

    def load(self):
        if not self.layout_path.exists():
            raise FileNotFoundError(f"Maze layout not found: {self.layout_path}")

        lines = [
            line.strip()
            for line in self.layout_path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]

        if not lines:
            raise ValueError("Maze layout is empty.")

        width = len(lines[0])
        if any(len(line) != width for line in lines):
            raise ValueError("Maze layout must be rectangular.")

        allowed = {"1", "0", "S", "E"}
        starts, exits = [], []

        for r, line in enumerate(lines):
            for c, char in enumerate(line):
                if char not in allowed:
                    raise ValueError(f"Invalid maze character {char!r} at row {r}, col {c}.")
                if char == "S":
                    starts.append((r, c))
                elif char == "E":
                    exits.append((r, c))

        if len(starts) != 1 or len(exits) != 1:
            raise ValueError("Maze must contain exactly one S start and one E exit.")

        self.rows = lines
        self.start = starts[0]
        self.exit = exits[0]

    @property
    def height(self):
        return len(self.rows)

    @property
    def width(self):
        return len(self.rows[0])

    def cell_center(self, row, col):
        x = (col - (self.width - 1) / 2.0) * self.cell_size
        z = (row - (self.height - 1) / 2.0) * self.cell_size
        return x, z

    def world_to_cell(self, x, z):
        col = round(x / self.cell_size + (self.width - 1) / 2.0)
        row = round(z / self.cell_size + (self.height - 1) / 2.0)
        return col, row

    def char_at(self, row, col):
        if row < 0 or row >= self.height or col < 0 or col >= self.width:
            return self.WALL
        return self.rows[row][col]

    def is_wall(self, row, col):
        return self.char_at(row, col) == self.WALL

    def is_exit_cell(self, x, z):
        col, row = self.world_to_cell(x, z)
        return (row, col) == self.exit

    def start_world_position(self):
        row, col = self.start
        return self.cell_center(row, col)

    def exit_world_position(self):
        row, col = self.exit
        return self.cell_center(row, col)

    def wall_cells(self):
        for row, line in enumerate(self.rows):
            for col, char in enumerate(line):
                if char == self.WALL:
                    yield row, col

    def colliders(self):
        """Wall rectangles (min_x, min_z, max_x, max_z) for core/collision.py.

        Wall cells that touch each other in a row are merged into one rectangle,
        so the player is checked against about 50 rectangles instead of 119.
        """
        half = self.cell_size / 2.0
        rects = []
        for row, line in enumerate(self.rows):
            col = 0
            while col < self.width:
                if line[col] != self.WALL:
                    col += 1
                    continue
                first = col
                while col < self.width and line[col] == self.WALL:
                    col += 1
                x0, z = self.cell_center(row, first)
                x1, _ = self.cell_center(row, col - 1)
                rects.append((x0 - half, z - half, x1 + half, z + half))
        return rects

    def is_reachable(self):
        """Breadth-first check that E can be reached from S."""
        from collections import deque

        queue = deque([self.start])
        visited = {self.start}

        while queue:
            row, col = queue.popleft()
            if (row, col) == self.exit:
                return True
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nxt = (row + dr, col + dc)
                nr, nc = nxt
                if (0 <= nr < self.height and 0 <= nc < self.width
                        and self.char_at(nr, nc) != self.WALL
                        and nxt not in visited):
                    visited.add(nxt)
                    queue.append(nxt)
        return False