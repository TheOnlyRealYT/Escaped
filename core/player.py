"""Player: WASD movement. Moves the camera and asks collision.py if it may."""
import config
from core.collision import move_with_collision


class Player:
    def __init__(self, camera):
        self.camera = camera

    @property
    def position(self):
        return tuple(self.camera.position)

    def set_position(self, x, y, z):
        self.camera.position = [x, y, z]

    def update(self, dt, keys, colliders):
        fx, fz = self.camera.forward_flat()
        rx, rz = self.camera.right_flat()

        mx = mz = 0.0
        if "w" in keys:
            mx += fx
            mz += fz
        if "s" in keys:
            mx -= fx
            mz -= fz
        if "d" in keys:
            mx += rx
            mz += rz
        if "a" in keys:
            mx -= rx
            mz -= rz

        length = (mx * mx + mz * mz) ** 0.5
        if length == 0:
            return
        
        
        speed = config.WALK_SPEED
        if "shift" in keys:
            speed *= config.RUN_MULTIPLIER
        step = speed * dt / length  # normalized: diagonals aren't faster
        x, _, z = self.camera.position
        x, z = move_with_collision(x, z, mx * step, mz * step, colliders)
        self.camera.position = [x, config.EYE_HEIGHT, z]
