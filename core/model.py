"""Model loader: OBJ + MTL + PNG textures -> one OpenGL display list.

Shared by all levels:

    from core.model import load_model
    bed = load_model(asset("bedroom", "bed.obj"), fit_height=0.6, position=(2, 0, 1))
    ...
    glCallList(bed)          # in Level.draw()

Models downloaded from the internet usually have the wrong size or position,
so load_model can fix that:
    scale        multiply the size (ignored if fit_height is given)
    fit_height   scale the model so it is this tall, in meters
    ground       move it so it stands on y = 0, centered on x/z (default True)
    position     where to put it in the room (x, y, z)
    rotation_y   turn it around the vertical axis, in degrees

The file is read ONCE; each frame only glCallList runs.
"""
import os

from OpenGL.GL import *
from OpenGL.GLU import *
from PIL import Image

import config

_texture_cache = {}


# ---------------------------------------------------------------- textures
def load_texture(path):
    """Load a PNG (max 1024x1024, flipped vertically) and return its GL id."""
    if path in _texture_cache:
        return _texture_cache[path]

    img = Image.open(path).convert("RGBA")
    limit = config.MAX_TEXTURE_SIZE
    if max(img.size) > limit:
        img.thumbnail((limit, limit))
    flip = getattr(Image, "Transpose", Image).FLIP_TOP_BOTTOM
    img = img.transpose(flip)

    tex = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tex)
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    w, h = img.size
    gluBuild2DMipmaps(GL_TEXTURE_2D, GL_RGBA, w, h, GL_RGBA, GL_UNSIGNED_BYTE, img.tobytes())
    _texture_cache[path] = tex
    return tex


# ---------------------------------------------------------------- parsing
def parse_mtl(path):
    """Return {material_name: {'color': (r, g, b), 'texture': path or None}}."""
    materials = {}
    current = None
    folder = os.path.dirname(path)
    with open(path, "r", errors="ignore") as f:
        for line in f:
            parts = line.split()
            if not parts or parts[0].startswith("#"):
                continue
            key = parts[0]
            if key == "newmtl":
                current = {"color": (0.8, 0.8, 0.8), "texture": None}
                materials[" ".join(parts[1:])] = current
            elif current is None:
                continue
            elif key == "Kd" and len(parts) >= 4:
                current["color"] = tuple(float(v) for v in parts[1:4])
            elif key == "map_Kd" and len(parts) >= 2:
                name = " ".join(parts[1:]).split()[-1].replace("\\", "/")
                current["texture"] = os.path.join(folder, name)
    return materials


def _resolve(index, count):
    """OBJ indices start at 1; negative ones count from the end; empty = None."""
    if not index:
        return None
    i = int(index)
    return i - 1 if i > 0 else count + i


def parse_obj(path):
    """Read an OBJ file.

    Returns (vertices, texcoords, normals, groups, mtl_file) where groups is
    {material_name: [triangle, ...]} and a triangle is 3 x (v, vt, vn) indices.
    """
    vertices, texcoords, normals = [], [], []
    groups = {}
    material = "default"
    mtl_file = None

    with open(path, "r", errors="ignore") as f:
        for line in f:
            parts = line.split()
            if not parts or parts[0].startswith("#"):
                continue
            key = parts[0]
            if key == "v":
                vertices.append(tuple(float(v) for v in parts[1:4]))
            elif key == "vt":
                texcoords.append((float(parts[1]), float(parts[2])))
            elif key == "vn":
                normals.append(tuple(float(v) for v in parts[1:4]))
            elif key == "mtllib":
                mtl_file = " ".join(parts[1:])
            elif key == "usemtl":
                material = " ".join(parts[1:])
            elif key == "f":
                corners = []
                for token in parts[1:]:
                    bits = (token.split("/") + ["", ""])[:3]
                    corners.append((
                        _resolve(bits[0], len(vertices)),
                        _resolve(bits[1], len(texcoords)),
                        _resolve(bits[2], len(normals)),
                    ))
                tris = groups.setdefault(material, [])
                for i in range(1, len(corners) - 1):  # fan: handles quads and n-gons
                    tris.append((corners[0], corners[i], corners[i + 1]))
    return vertices, texcoords, normals, groups, mtl_file


# ---------------------------------------------------------------- loading
def load_model(path, scale=1.0, position=(0.0, 0.0, 0.0), rotation_y=0.0,
               fit_height=None, ground=True):
    """Read an OBJ (+MTL) and compile it into a display list. Returns the list id.

    Needs an OpenGL context, so call it from Level.load(), not at import time.
    """
    vertices, texcoords, normals, groups, mtl_file = parse_obj(path)
    if not vertices:
        raise ValueError("No vertices found in " + path)

    materials = {}
    if mtl_file:
        mtl_path = os.path.join(os.path.dirname(path), mtl_file)
        if os.path.exists(mtl_path):
            materials = parse_mtl(mtl_path)

    xs = [v[0] for v in vertices]
    ys = [v[1] for v in vertices]
    zs = [v[2] for v in vertices]
    center_x = (min(xs) + max(xs)) / 2.0
    center_z = (min(zs) + max(zs)) / 2.0
    min_y = min(ys)
    height = max(ys) - min_y
    if fit_height and height > 0:
        scale = fit_height / height

    list_id = glGenLists(1)
    glNewList(list_id, GL_COMPILE)
    glPushMatrix()
    glTranslatef(*position)
    glRotatef(rotation_y, 0.0, 1.0, 0.0)
    glScalef(scale, scale, scale)
    if ground:
        glTranslatef(-center_x, -min_y, -center_z)

    for name, triangles in groups.items():
        mat = materials.get(name, {"color": (0.8, 0.8, 0.8), "texture": None})
        texture = None
        if mat["texture"] and os.path.exists(mat["texture"]):
            texture = load_texture(mat["texture"])

        if texture is not None:
            glEnable(GL_TEXTURE_2D)
            glBindTexture(GL_TEXTURE_2D, texture)
            glColor3f(1.0, 1.0, 1.0)  # white so the texture is not tinted
        else:
            glDisable(GL_TEXTURE_2D)
            glColor3f(*mat["color"])

        glBegin(GL_TRIANGLES)
        for tri in triangles:
            for v_i, t_i, n_i in tri:
                if n_i is not None:
                    glNormal3f(*normals[n_i])
                if t_i is not None:
                    glTexCoord2f(*texcoords[t_i])
                glVertex3f(*vertices[v_i])
        glEnd()

    glDisable(GL_TEXTURE_2D)
    glColor3f(1.0, 1.0, 1.0)
    glPopMatrix()
    glEndList()
    return list_id
