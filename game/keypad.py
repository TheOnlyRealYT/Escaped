"""Keypad: the numeric code lock (computer, lockbox, ...).

Pure logic, no OpenGL. state.py feeds it keys, ui.py draws it.

    keypad.open("0415", on_success)   # the code is a STRING: 415 would lose the 0
    keypad.press("0")                 # digits type
    keypad.press("\\r")               # Enter checks the code
    keypad.press("\\x08")             # Backspace deletes one digit
    keypad.press("e")                 # E or Q close it without answering

A wrong code clears the entry and sets `flash`, which counts down to 0 so the
UI can show it in red for a moment. A right code closes the keypad and THEN
calls on_success, so on_success may open another keypad.
"""

OK, WRONG, SHORT = "ok", "wrong", "short"

DIGITS = "0123456789"
BACKSPACE_KEYS = ("\x08", "\x7f")      # Backspace, Delete
ENTER_KEYS = ("\r", "\n")
CLOSE_KEYS = ("e", "q")                # Esc is taken by window.py (mouse capture)
FLASH_SECONDS = 0.5


class Keypad:
    def __init__(self):
        self.active = False
        self.code = ""
        self.entry = ""
        self.title = "Enter the code"
        self.on_success = None
        self.flash = 0.0           # > 0 for a moment after a wrong try

    def open(self, code, on_success=None, title=None):
        if not isinstance(code, str):
            raise TypeError("pass the keypad code as a string like '0415', not %r "
                            "(a number loses its leading zeros)" % (code,))
        if not code or any(c not in DIGITS for c in code):
            raise ValueError("a keypad code must be made of digits 0-9, got %r" % (code,))
        self.active = True
        self.code = code
        self.entry = ""
        self.on_success = on_success
        self.title = title or "Enter the code"
        self.flash = 0.0

    def close(self):
        self.active = False
        self.entry = ""
        self.on_success = None
        self.flash = 0.0

    def update(self, dt):
        if self.flash > 0:
            self.flash = max(0.0, self.flash - dt)

    def type_digit(self, digit):
        if len(self.entry) < len(self.code):
            self.entry += digit

    def backspace(self):
        self.entry = self.entry[:-1]

    def submit(self):
        """Check the entry. Returns OK, WRONG or SHORT (not enough digits yet)."""
        if len(self.entry) < len(self.code):
            self.flash = FLASH_SECONDS
            return SHORT
        if self.entry == self.code:
            callback = self.on_success
            self.close()                 # close first: the callback may open another keypad
            if callback is not None:
                callback()
            return OK
        self.entry = ""
        self.flash = FLASH_SECONDS
        return WRONG

    def press(self, key):
        """Handle one key (a single lowercase character). Returns submit()'s result or None."""
        if not self.active or len(key) != 1:
            return None
        if key in DIGITS:
            self.type_digit(key)
        elif key in BACKSPACE_KEYS:
            self.backspace()
        elif key in ENTER_KEYS:
            return self.submit()
        elif key in CLOSE_KEYS:
            self.close()
        return None
