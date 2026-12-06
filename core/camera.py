"""Camera: first-person view. Stores position + yaw/pitch.

Player moves the camera (camera.position); Camera only turns and looks.
Convention: yaw 0 looks toward -Z (Y up, -Z forward).
"""
import math

import config


class Camera:
    def __init__(self, position=(0.0, config.EYE_HEIGHT, 0.0)):
        self.position = list(position)
        self.yaw = 0.0    # degrees, left/right
        self.pitch = 0.0  # degrees, up/down

    def rotate(self, dx, dy):
        """dx, dy: mouse movement in pixels."""
        self.yaw += dx * config.MOUSE_SENSITIVITY
        self.pitch -= dy * config.MOUSE_SENSITIVITY
        self.pitch = max(-config.MAX_PITCH, min(config.MAX_PITCH, self.pitch))

    def view_direction(self):
        """Unit vector the camera looks along (includes pitch)."""
        yaw, pitch = math.radians(self.yaw), math.radians(self.pitch)
        return (
            math.sin(yaw) * math.cos(pitch),
            math.sin(pitch),
            -math.cos(yaw) * math.cos(pitch),
        )

    def forward_flat(self):
        """Forward on the floor plane (x, z), used for walking."""
        yaw = math.radians(self.yaw)
        return (math.sin(yaw), -math.cos(yaw))

    def right_flat(self):
        yaw = math.radians(self.yaw)
        return (math.cos(yaw), math.sin(yaw))

    def apply(self):
        """Call at the start of draw(): sets the modelview from the camera."""
        from OpenGL.GLU import gluLookAt  # imported here so the math is testable without OpenGL
        x, y, z = self.position
        dx, dy, dz = self.view_direction()
        gluLookAt(x, y, z, x + dx, y + dy, z + dz, 0.0, 1.0, 0.0)
