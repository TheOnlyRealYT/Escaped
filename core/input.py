"""Input: holds keyboard and mouse state. Knows nothing about GLUT.

window.py feeds events in; everyone else reads:
    input.keys             set of held keys, e.g. {'w', 'a', 'e'}
    input.consume_mouse()  (dx, dy) pixels moved since the last call
    input.captured         True while the mouse controls the camera
"""


class Input:
    def __init__(self):
        self.keys = set()
        self.captured = True
        self._dx = 0
        self._dy = 0

    # ---- fed by window.py ----
    def key_down(self, key):
        self.keys.add(self._name(key))

    def key_up(self, key):
        self.keys.discard(self._name(key))
    
    def set_key(self, name, down):
        """For keys GLUT does not report as normal keys, like 'shift'."""
        if down:
            self.keys.add(name)
        else:
            self.keys.discard(name)
    
    def mouse_moved(self, x, y, center_x, center_y):
        """Record movement relative to the window center.

        Returns True if the pointer should be warped back to the center.
        """
        if not self.captured:
            return False
        dx, dy = x - center_x, y - center_y
        if dx == 0 and dy == 0:
            return False  # this is the event caused by our own warp
        self._dx += dx
        self._dy += dy
        return True

    # ---- read by the game ----
    def consume_mouse(self):
        dx, dy = self._dx, self._dy
        self._dx = self._dy = 0
        return dx, dy

    @staticmethod
    def _name(key):
        if isinstance(key, bytes):
            return key.decode("latin-1").lower()
        return str(key).lower()
