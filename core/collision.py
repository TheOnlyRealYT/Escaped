"""Collision: the player is a circle, colliders are rectangles on the floor.

A collider is (min_x, min_z, max_x, max_z). No jumping, no physics.
"""
import config


def circle_hits_rect(x, z, radius, rect):
    min_x, min_z, max_x, max_z = rect
    nearest_x = max(min_x, min(x, max_x))
    nearest_z = max(min_z, min(z, max_z))
    dx, dz = x - nearest_x, z - nearest_z
    return dx * dx + dz * dz < radius * radius


def blocked(x, z, colliders, radius=config.PLAYER_RADIUS):
    for rect in colliders:
        if circle_hits_rect(x, z, radius, rect):
            return True
    return False


def move_with_collision(x, z, dx, dz, colliders, radius=config.PLAYER_RADIUS):
    """Try X and Z separately so the player slides along walls."""
    if not blocked(x + dx, z, colliders, radius):
        x += dx
    if not blocked(x, z + dz, colliders, radius):
        z += dz
    return x, z
