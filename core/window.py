"""Window: GLUT setup, OpenGL defaults, projection, main loop.

The only file that calls glut* functions. Callbacks:
    update_cb(dt)   once per frame, dt in seconds
    draw_cb()       once per frame, with a cleared screen and identity modelview
"""
import sys
import time
import ctypes

from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *

import config


class Window:
    def __init__(self, title, width, height, update_cb, draw_cb, input_state):
        self.width = width
        self.height = height
        self.update_cb = update_cb
        self.draw_cb = draw_cb
        self.input = input_state
        self._last_time = None

        glutInit(sys.argv)
        glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
        glutInitWindowSize(width, height)
        glutCreateWindow(title.encode())

        self._init_gl()

        glutDisplayFunc(self._display)
        glutIdleFunc(self._idle)
        glutReshapeFunc(self._reshape)
        glutKeyboardFunc(self._key_down)
        glutKeyboardUpFunc(self._key_up)
        glutSpecialFunc(self._special_down)
        glutSpecialUpFunc(self._special_up)
        glutPassiveMotionFunc(self._mouse_move)
        glutMotionFunc(self._mouse_move)

        self.set_capture(True)

    # ---- setup ----
    def _init_gl(self):
        glClearColor(0.05, 0.05, 0.08, 1.0)
        glEnable(GL_DEPTH_TEST)
        if config.BACKFACE_CULLING:
            glEnable(GL_CULL_FACE)
            glCullFace(GL_BACK)

    def _reshape(self, w, h):
        self.width, self.height = w, max(h, 1)
        glViewport(0, 0, self.width, self.height)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(config.FOV, self.width / self.height,
                       config.NEAR_PLANE, config.FAR_PLANE)
        glMatrixMode(GL_MODELVIEW)

    # ---- main loop ----
    def _idle(self):
        now = time.perf_counter()
        if self._last_time is None:
            self._last_time = now
        dt = min(now - self._last_time, 0.05)  # clamp big frame spikes
        self._last_time = now
        held = self._shift_from_windows()
        if held is not None:
            self.input.set_key("shift", held)
        self.update_cb(dt)
        glutPostRedisplay()

    def _display(self):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        self.draw_cb()
        glutSwapBuffers()

    def run(self):
        glutMainLoop()

    # ---- events -> Input ----
    def _key_down(self, key, x, y):
        if key == b"\x1b":  # Esc frees / recaptures the mouse (Pair B: pause screen)
            self.set_capture(not self.input.captured)
            return
        self.input.key_down(key)

    def _key_up(self, key, x, y):
        self.input.key_up(key)
    
    _SHIFT_KEYS = (112, 113)  # GLUT_KEY_SHIFT_L, GLUT_KEY_SHIFT_R (FreeGLUT)   
    @staticmethod
    def _shift_from_windows():
        """True/False on Windows (asks the OS directly), None on other systems."""
        try:
            return bool(ctypes.windll.user32.GetAsyncKeyState(0x10) & 0x8000)
        except AttributeError:
            return None

    def _special_down(self, key, x, y):
        if key in self._SHIFT_KEYS:
            self.input.set_key("shift", True)

    def _special_up(self, key, x, y):
        if key in self._SHIFT_KEYS:
            self.input.set_key("shift", False)

    def _mouse_move(self, x, y):
        cx, cy = self.width // 2, self.height // 2
        if self.input.mouse_moved(x, y, cx, cy):
            glutWarpPointer(cx, cy)

    def set_capture(self, on):
        self.input.captured = on
        if on:
            glutSetCursor(GLUT_CURSOR_NONE)
            glutWarpPointer(self.width // 2, self.height // 2)
        else:
            glutSetCursor(GLUT_CURSOR_INHERIT)
