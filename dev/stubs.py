"""Fake game state for puzzle-logic tests (no window needed)."""


class FakeState:
    def __init__(self):
        self.inventory = set()
        self.player_pos = (0.0, 0.0, 0.0)
        self.keypad_open = False
        self.log = []

    def message(self, text, seconds=3.0):
        self.log.append(text)

    def open_keypad(self, code, on_success):
        self.log.append("keypad:" + str(code))
        on_success()                       # pretend the right code was typed

    def finish(self):
        self.log.append("finished")