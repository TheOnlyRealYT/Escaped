"""UI: draws the 2D overlay on top of the 3D scene.

    crosshair, "[E] prompt" for the object you aim at, on-screen messages,
    the items you carry, the keypad, and the end screen.

Call UI().draw(state, window_width, window_height) at the END of Game.draw(),
after the level has drawn. It switches to a pixel-based 2D view (origin at the
bottom-left), draws, and puts every OpenGL setting back, so the 3D scene is
not affected (the maze's fog, lights and textures are all restored).

Text uses GLUT bitmap fonts: plain ASCII / Latin-1 only.
"""
from OpenGL.GL import (
    GL_BLEND, GL_COLOR_BUFFER_BIT, GL_CULL_FACE, GL_CURRENT_BIT, GL_DEPTH_TEST,
    GL_ENABLE_BIT, GL_FOG, GL_LIGHTING, GL_LINE_BIT, GL_LINE_LOOP, GL_LINES,
    GL_MODELVIEW, GL_ONE_MINUS_SRC_ALPHA, GL_PROJECTION, GL_QUADS, GL_SRC_ALPHA,
    GL_TEXTURE_2D,
    glBegin, glBlendFunc, glColor4f, glDisable, glEnable, glEnd, glLineWidth,
    glLoadIdentity, glMatrixMode, glPopAttrib, glPopMatrix, glPushAttrib,
    glPushMatrix, glRasterPos2f, glVertex2f,
)
from OpenGL.GLU import gluOrtho2D
from OpenGL.GLUT import (
    GLUT_BITMAP_HELVETICA_12, GLUT_BITMAP_HELVETICA_18, GLUT_BITMAP_TIMES_ROMAN_24,
    glutBitmapCharacter, glutBitmapLength,
)

import config

FONT_SMALL = GLUT_BITMAP_HELVETICA_12
FONT = GLUT_BITMAP_HELVETICA_18
FONT_BIG = GLUT_BITMAP_TIMES_ROMAN_24

# colors are (r, g, b, alpha)
WHITE = (1.0, 1.0, 1.0, 1.0)
GREY = (0.75, 0.75, 0.78, 1.0)
YELLOW = (1.0, 0.85, 0.3, 1.0)
RED = (1.0, 0.35, 0.3, 1.0)
PANEL = (0.04, 0.04, 0.06, 0.78)
PANEL_EDGE = (0.8, 0.8, 0.85, 0.9)

def _fallback_char_width(font):
    """Only used if GLUT cannot measure text. (Font handles are ctypes objects:
    newer Pythons cannot hash them, so they must not be dict keys.)"""
    if font is FONT_SMALL:
        return 7
    if font is FONT_BIG:
        return 14
    return 10


# ---------------------------------------------------------------- small drawing helpers
def _rect(x0, y0, x1, y1, color):
    glColor4f(*color)
    glBegin(GL_QUADS)
    glVertex2f(x0, y0)
    glVertex2f(x1, y0)
    glVertex2f(x1, y1)
    glVertex2f(x0, y1)
    glEnd()


def _frame(x0, y0, x1, y1, color, width=2.0):
    glColor4f(*color)
    glLineWidth(width)
    glBegin(GL_LINE_LOOP)
    glVertex2f(x0, y0)
    glVertex2f(x1, y0)
    glVertex2f(x1, y1)
    glVertex2f(x0, y1)
    glEnd()


def _text_width(text, font):
    try:
        return glutBitmapLength(font, text.encode("latin-1", "replace"))
    except Exception:
        return len(text) * _fallback_char_width(font)


def _text(x, y, text, color=WHITE, font=FONT):
    """Draw text with its baseline-left corner at (x, y)."""
    glColor4f(*color)
    glRasterPos2f(x, y)
    for ch in text:
        code = ord(ch)
        glutBitmapCharacter(font, code if code < 256 else ord("?"))


def _text_centered(cx, y, text, color=WHITE, font=FONT):
    _text(cx - _text_width(text, font) / 2.0, y, text, color, font)


def _label_box(cx, y0, text, color=WHITE, font=FONT, height=30):
    """A dark box with centered text, bottom edge at y0."""
    w = _text_width(text, font) + 28
    _rect(cx - w / 2.0, y0, cx + w / 2.0, y0 + height, PANEL)
    _text_centered(cx, y0 + height / 2.0 - 6, text, color, font)


def format_time(seconds):
    minutes, secs = divmod(int(seconds), 60)
    return "%02d:%02d" % (minutes, secs)


# ---------------------------------------------------------------- the overlay
class UI:
    def draw(self, state, width, height):
        self._begin(width, height)
        try:
            if state.finished:
                self._end_screen(state, width, height)
                return
            self._crosshair(state, width, height)
            self._prompt(state, width, height)
            self._items(state)
            self._messages(state, width, height)
            if state.keypad.active:
                self._keypad(state.keypad, width, height)
        finally:
            self._end()

    # ---- 2D mode on / off ----
    @staticmethod
    def _begin(width, height):
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_CURRENT_BIT | GL_LINE_BIT)
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        gluOrtho2D(0, width, 0, height)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        for flag in (GL_DEPTH_TEST, GL_LIGHTING, GL_FOG, GL_TEXTURE_2D, GL_CULL_FACE):
            glDisable(flag)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    @staticmethod
    def _end():
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
        glPopMatrix()
        glPopAttrib()

    # ---- parts ----
    @staticmethod
    def _crosshair(state, width, height):
        cx, cy = width / 2.0, height / 2.0
        aiming = state.target is not None and not state.keypad.active
        size = 9 if aiming else 6
        glColor4f(*(YELLOW if aiming else (1.0, 1.0, 1.0, 0.7)))
        glLineWidth(2.0)
        glBegin(GL_LINES)
        glVertex2f(cx - size, cy)
        glVertex2f(cx + size, cy)
        glVertex2f(cx, cy - size)
        glVertex2f(cx, cy + size)
        glEnd()

    @staticmethod
    def _prompt(state, width, height):
        target = state.target
        if target is None or state.keypad.active:
            return
        key = config.INTERACT_KEY.upper()
        _label_box(width / 2.0, height / 2.0 - 70, "[%s] %s" % (key, target.prompt))

    @staticmethod
    def _items(state):
        labels = state.inventory.labels()
        if not labels:
            return
        _text(20, 58, "Items", GREY, FONT_SMALL)
        x = 20
        for name in labels:
            w = _text_width(name, FONT) + 24
            _rect(x, 20, x + w, 50, PANEL)
            _frame(x, 20, x + w, 50, PANEL_EDGE, 1.5)
            _text(x + 12, 28, name, WHITE, FONT)
            x += w + 8

    @staticmethod
    def _messages(state, width, height):
        y = height - 56
        for text, seconds_left in state.messages:
            fade = min(1.0, seconds_left / 0.5)       # fade out during the last half second
            color = (1.0, 1.0, 1.0, fade)
            w = _text_width(text, FONT) + 28
            cx = width / 2.0
            _rect(cx - w / 2.0, y, cx + w / 2.0, y + 30, (PANEL[0], PANEL[1], PANEL[2], PANEL[3] * fade))
            _text_centered(cx, y + 9, text, color, FONT)
            y -= 36

    @staticmethod
    def _keypad(keypad, width, height):
        n = len(keypad.code)
        slot_w, gap = 48, 10
        slots_w = n * slot_w + (n - 1) * gap
        panel_w = max(480, slots_w + 80)
        panel_h = 230
        cx, cy = width / 2.0, height / 2.0
        x0, y0 = cx - panel_w / 2.0, cy - panel_h / 2.0
        flashing = keypad.flash > 0
        edge = RED if flashing else PANEL_EDGE

        _rect(x0, y0, x0 + panel_w, y0 + panel_h, (0.0, 0.0, 0.0, 0.6) if not flashing else (0.25, 0.02, 0.02, 0.85))
        _frame(x0, y0, x0 + panel_w, y0 + panel_h, edge, 3.0)
        _text_centered(cx, y0 + panel_h - 42, keypad.title, WHITE, FONT_BIG)

        sx = cx - slots_w / 2.0
        sy = y0 + 84
        for i in range(n):
            bx = sx + i * (slot_w + gap)
            _rect(bx, sy, bx + slot_w, sy + 60, (0.12, 0.12, 0.15, 0.95))
            _frame(bx, sy, bx + slot_w, sy + 60, edge, 2.0)
            if i < len(keypad.entry):
                _text_centered(bx + slot_w / 2.0, sy + 20, keypad.entry[i], WHITE, FONT_BIG)

        hint = "0-9 type    Backspace delete    Enter confirm    E close"
        _text_centered(cx, y0 + 28, hint, GREY, FONT_SMALL)

    @staticmethod
    def _end_screen(state, width, height):
        cx, cy = width / 2.0, height / 2.0
        _rect(0, 0, width, height, (0.0, 0.0, 0.0, 0.75))
        _text_centered(cx, cy + 30, "You escaped!", YELLOW, FONT_BIG)
        _text_centered(cx, cy - 10, "Time  " + format_time(state.elapsed), WHITE, FONT)
        _text_centered(cx, cy - 50, "Thanks for playing. Close the window to exit.", GREY, FONT_SMALL)