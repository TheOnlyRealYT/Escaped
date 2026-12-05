
"""LEVEL 3: Night-time hedge maze (TEAM A).

The maze layout is loaded from maze_layout.txt.
Coordinates: X/Y are the floor plane; Z is up.
"""

import math
import os

import config
from core.contracts import Level
from levels.maze_grid import load_layout

try:
    from panda3d.core import (
        AmbientLight, Fog, Geom, GeomNode, GeomTriangles,
        GeomVertexData, GeomVertexFormat, GeomVertexWriter,
        Point3, Vec4, DirectionalLight
    )
except ImportError:
    pass


CELL = 2.0
WALL_HEIGHT = 2.6
QUAD = 0.5
FOG_COLOR = (0.02, 0.03, 0.06)

LAYOUT_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "maze_layout.txt"
)


class MeshBuilder:
    """Collects coloured quads into one GeomNode."""

    def __init__(self, name):
        self.name = name
        self.vdata = GeomVertexData(
            name, GeomVertexFormat.getV3n3c4(), Geom.UHStatic
        )
        self.vertex = GeomVertexWriter(self.vdata, "vertex")
        self.normal = GeomVertexWriter(self.vdata, "normal")
        self.color = GeomVertexWriter(self.vdata, "color")
        self.triangles = GeomTriangles(Geom.UHStatic)
        self.count = 0

    def quad(self, origin, du, dv, normal, color):
        nu = max(1, round(math.sqrt(sum(v * v for v in du)) / QUAD))
        nv = max(1, round(math.sqrt(sum(v * v for v in dv)) / QUAD))

        for i in range(nu):
            for j in range(nv):
                for a, b in (
                    (i, j), (i + 1, j),
                    (i + 1, j + 1), (i, j + 1)
                ):
                    self.vertex.addData3(
                        origin[0] + du[0] * a / nu + dv[0] * b / nv,
                        origin[1] + du[1] * a / nu + dv[1] * b / nv,
                        origin[2] + du[2] * a / nu + dv[2] * b / nv
                    )
                    self.normal.addData3(*normal)
                    self.color.addData4(*color, 1.0)

                n = self.count
                self.triangles.addVertices(n, n + 1, n + 2)
                self.triangles.addVertices(n, n + 2, n + 3)
                self.count += 4

    def node(self):
        geom = Geom(self.vdata)
        geom.addPrimitive(self.triangles)
        node = GeomNode(self.name)
        node.addGeom(geom)
        return node


class MazeLevel(Level):
    name = "Maze"
    clear_color = FOG_COLOR
    use_fog = True
    use_flashlight = True

    def __init__(self):
        self.grid = None
        self.spawn = (0.0, 0.0, config.EYE_HEIGHT)
        self.spawn_heading = 270.0
        self.colliders = []
        self.root = None
        self.fog = None
        self.ambient = None
        self.directional = None

    def cell_center(self, row, col):
        """Return the world-space center of a grid cell."""
        x = (col + 0.5) * CELL - self.grid.width * CELL / 2
        y = (self.grid.height - row - 0.5) * CELL
        return (x, y, 0.0)

    def build_logic(self):
        """Load the map and build spawn/collision data without Panda3D."""
        self.grid = load_layout(LAYOUT_PATH)

        start_row, start_col = self.grid.start
        self.spawn = (
            (start_col + 0.5) * CELL - self.grid.width * CELL / 2,
            (self.grid.height - start_row) * CELL - CELL / 2,
            config.EYE_HEIGHT
        )

        self.spawn_heading = 270.0

        self.colliders = []
        for r0, c0, r1, c1 in self.grid.wall_rectangles():
            x0 = c0 * CELL - self.grid.width * CELL / 2
            x1 = (c1 + 1) * CELL - self.grid.width * CELL / 2
            y0 = (self.grid.height - r1 - 1) * CELL
            y1 = (self.grid.height - r0) * CELL
            self.colliders.append((x0, y0, x1, y1))

        return self

    def build_mesh(self, parent):
        """Build the maze floor and hedge walls."""
        if self.grid is None:
            self.build_logic()

        builder = MeshBuilder("maze_mesh")

        # Floor: one quad for every walkable cell.
        for r in range(self.grid.height):
            for c in range(self.grid.width):
                if self.grid.is_wall(r, c):
                    continue

                x0 = c * CELL - self.grid.width * CELL / 2
                y0 = (self.grid.height - r - 1) * CELL

                builder.quad(
                    (x0, y0, 0),
                    (CELL, 0, 0),
                    (0, CELL, 0),
                    (0, 0, 1),
                    (0.12, 0.20, 0.10)
                )

        # Wall top and four vertical sides.
        for r in range(self.grid.height):
            for c in range(self.grid.width):
                if not self.grid.is_wall(r, c):
                    continue

                x0 = c * CELL - self.grid.width * CELL / 2
                y0 = (self.grid.height - r - 1) * CELL
                x1 = x0 + CELL
                y1 = y0 + CELL

                green = (0.08, 0.18, 0.06)

                builder.quad(
                    (x0, y0, WALL_HEIGHT),
                    (CELL, 0, 0), (0, CELL, 0),
                    (0, 0, 1), green
                )

                builder.quad(
                    (x0, y0, 0),
                    (CELL, 0, 0), (0, 0, WALL_HEIGHT),
                    (0, -1, 0), green
                )
                builder.quad(
                    (x0, y1, 0),
                    (CELL, 0, 0), (0, 0, WALL_HEIGHT),
                    (0, 1, 0), green
                )
                builder.quad(
                    (x0, y0, 0),
                    (0, CELL, 0), (0, 0, WALL_HEIGHT),
                    (-1, 0, 0), green
                )
                builder.quad(
                    (x1, y0, 0),
                    (0, CELL, 0), (0, 0, WALL_HEIGHT),
                    (1, 0, 0), green
                )

        mesh = parent.attachNewNode(builder.node())
        mesh.setTwoSided(True)
        return mesh

    def load(self, base):
        """Create the visible maze and its lighting."""
        self.build_logic()

        self.root = base.render.attachNewNode("maze_root")
        self.build_mesh(self.root)

        from core.collision import attach_boxes
        attach_boxes(self.root, self.colliders)

        if self.use_fog:
            self.fog = Fog("maze_fog")
            self.fog.setColor(*FOG_COLOR, 1)
            self.fog.setExpDensity(0.035)
            base.render.setFog(self.fog)

        self.ambient = AmbientLight("maze_ambient")
        self.ambient.setColor(Vec4(0.20, 0.20, 0.24, 1))
        ambient_np = self.root.attachNewNode(self.ambient)
        base.render.setLight(ambient_np)

        self.directional = DirectionalLight("maze_light")
        self.directional.setColor(Vec4(0.35, 0.35, 0.30, 1))
        light_np = self.root.attachNewNode(self.directional)
        light_np.setHpr(45, -60, 0)
        base.render.setLight(light_np)

        return self

    def unload(self, base=None):
        """Remove maze objects and lighting."""
        if self.root is not None:
            self.root.removeNode()
            self.root = None

        if base is not None:
            base.render.clearFog()
            base.render.clearLight()

        self.fog = None
        self.ambient = None
        self.directional = None
