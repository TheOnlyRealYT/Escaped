
"""Textures for walls, floors and so on.

Put the PNG files in:   assets/textures/
and write their names in FILES below. A level then does:

    from core import textures

    def load(self):                       # needs the OpenGL context
        self.tex_floor = textures.get("floor")    # a GL id, or None if the file is missing
        ...
        glNewList(...)                    # load textures BEFORE this line
        textures.use(self.tex_floor, (0.35, 0.3, 0.25))   # texture, or plain color if None
        glBegin(GL_QUADS)
        glTexCoord2f(0, 0); glVertex3f(...)    # one glTexCoord2f before every glVertex3f
        ...
        glEnd()
        textures.done()

To stop a texture from stretching, make the coordinates grow with the size in
meters: u = width_in_meters / TILE_SIZE. The image then repeats every TILE_SIZE meters.
"""
import os

from OpenGL.GL import *

from core.model import load_texture
from core.paths import asset

FOLDER = "textures"            # assets/<FOLDER>/
# role -> file name inside the folder. EDIT THESE to match your files.
# Use only the DIFFUSE (color) map of a PBR set: normal / displacement / roughness
# maps need shaders and do nothing in legacy OpenGL.
# None = no texture for that role (plain color). Two roles may share one file.
FILES = {
    "floor": "mud.png",
    "wall": "wall.png",
    "ceiling": None,
    "box": None,
}
TILE_SIZE = 2.0                # meters covered by one repeat of the image

_warned = set()


def get(role):
    """GL texture id for a role, or None when the file is missing (the game still runs)."""
    name = FILES.get(role)
    if not name:  # None or "" = no texture for this role on purpose: plain color, no warning
        return None
    path = asset(FOLDER, name)
    if not os.path.exists(path):
        if role not in _warned:
            _warned.add(role)
            print("[textures] file not found:", path, "- using a plain color for", role)
        return None
    return load_texture(path)


def use(texture, fallback_color=(0.7, 0.7, 0.7)):
    """Start drawing with a texture, or with fallback_color when texture is None."""
    if texture is None:
        glDisable(GL_TEXTURE_2D)
        glColor3f(*fallback_color)
    else:
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, texture)
        glColor3f(1.0, 1.0, 1.0)  # white: the texture shows with its own colors


def done():
    """Stop texturing, so the next things are drawn with plain colors."""
    glDisable(GL_TEXTURE_2D)