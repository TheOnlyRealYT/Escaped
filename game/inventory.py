"""Inventory: the items the player is carrying.

It behaves like a set of item names, as core/contracts.py promises:

    state.inventory.add("bedroom_key")
    "bedroom_key" in state.inventory
    state.inventory.discard("bedroom_key")

but it remembers the order items were picked up, so the HUD shows them in a
stable order. Item names are plain strings: pick one spelling per item and use
it everywhere ("bedroom_key", never "Bedroom Key" in one place and
"bedroom_key" in another).
"""
from collections.abc import MutableSet

# Nicer names for the HUD. Items that are not listed here are shown as their
# id with underscores turned into spaces: "bedroom_key" -> "Bedroom key".
ITEM_LABELS = {
    # "tv_remote": "TV remote",
}


def label(item):
    name = ITEM_LABELS.get(item)
    if name:
        return name
    text = str(item).replace("_", " ").strip()
    return text[:1].upper() + text[1:]


class Inventory(MutableSet):
    def __init__(self, items=()):
        self._items = {}   # a dict keeps the order things were added
        for item in items:
            self.add(item)

    # ---- the set interface (MutableSet fills in |=, -=, remove, ...) ----
    def __contains__(self, item):
        return item in self._items

    def __iter__(self):
        return iter(list(self._items))   # a copy: safe to change while looping

    def __len__(self):
        return len(self._items)

    def add(self, item):
        self._items[item] = None

    def discard(self, item):
        self._items.pop(item, None)

    def __repr__(self):
        return "Inventory(%r)" % list(self._items)

    # ---- extras ----
    def update(self, *others):
        for other in others:
            for item in other:
                self.add(item)

    def has_all(self, *items):
        return all(item in self._items for item in items)

    def take(self, item):
        """Remove the item if it is there. Returns True if it was."""
        if item in self._items:
            del self._items[item]
            return True
        return False

    def labels(self):
        """The names to show on screen, in pick-up order."""
        return [label(item) for item in self._items]
