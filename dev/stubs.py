"""Stand-ins for other pairs' work, so you can run the game before they finish.

StubState replaces Pair B's real state/UI: messages and the keypad just print.
When Pair B delivers, swap it in core/game.py (one line).
"""


class StubState:
    def __init__(self):
        self.inventory = set()
        self.player_pos = (0.0, 1.6, 0.0)
        self.view_dir = (0.0, 0.0, -1.0)

    def message(self, text):
        print("[message]", text)

    def open_keypad(self, code, on_success):
        print("[keypad] code is", code, "(stub: opening immediately)")
        on_success()
