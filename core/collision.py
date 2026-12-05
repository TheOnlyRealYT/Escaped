"""Collision: CollisionTraverser + pusher + wall solids.

A collider is a floor-plane box (min_x, min_y, max_x, max_y). Levels keep a
list of these (Level.colliders); attach_boxes() turns the list into real Panda
CollisionBox solids. The player is a CollisionSphere, and the pusher slides it
along walls automatically.

The plain functions at the top (box_blocks, any_blocked, point_in_box) use no
Panda3D at all, so they can be unit-tested.
"""
import config

try:
    from panda3d.core import (BitMask32, CollisionBox, CollisionHandlerPusher, CollisionNode,
                              CollisionSphere, CollisionTraverser, Point3)
except ImportError:          # logic tests on a machine without Panda3D
    pass

COLLIDER_HEIGHT = 3.0        # walls block from the floor up to here


# --------------------------- pure helpers (no Panda3D) ---------------------------
def box_blocks(box, x, y, radius):
    """True if a player circle at (x, y) would overlap the box."""
    return (box[0] - radius < x < box[2] + radius and
            box[1] - radius < y < box[3] + radius)


def any_blocked(boxes, x, y, radius):
    return any(box_blocks(b, x, y, radius) for b in boxes)


def point_in_box(box, x, y):
    return box[0] <= x <= box[2] and box[1] <= y <= box[3]


# --------------------------- Panda3D part ---------------------------
def _wall_mask():
    return BitMask32.bit(1)


def attach_boxes(parent, boxes, height=COLLIDER_HEIGHT, name="walls"):
    """Make one CollisionNode (child of `parent`) holding a solid per box."""
    node = CollisionNode(name)
    node.setFromCollideMask(BitMask32.allOff())      # walls never collide actively...
    node.setIntoCollideMask(_wall_mask())            # ...they are only hit by the player
    for x0, y0, x1, y1 in boxes:
        node.addSolid(CollisionBox(Point3(x0, y0, 0.0), Point3(x1, y1, height)))
    return parent.attachNewNode(node)


class CollisionSystem:
    """Owns the traverser and pusher. ShowBase runs base.cTrav every frame by itself."""

    def __init__(self, base, player):
        self.traverser = CollisionTraverser("traverser")
        self.pusher = CollisionHandlerPusher()
        self.pusher.setHorizontal(True)              # push sideways only, never up/down

        node = CollisionNode("player_collider")
        # a sphere at waist height, so it meets walls but not the floor
        node.addSolid(CollisionSphere(0, 0, 0.9, config.PLAYER_RADIUS))
        node.setFromCollideMask(_wall_mask())
        node.setIntoCollideMask(BitMask32.allOff())
        self.player_np = player.node.attachNewNode(node)

        self.pusher.addCollider(self.player_np, player.node)
        self.traverser.addCollider(self.player_np, self.pusher)
        base.cTrav = self.traverser