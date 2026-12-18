"""Gemeinsame Hilfsmittel für Tests."""


class ScriptedRng:
    """Liefert vorgegebene Zufallswerte in fester Reihenfolge."""

    def __init__(self, *values):
        self._values = list(values)

    def randint(self, low, high):
        return self._values.pop(0)

    @property
    def unused(self):
        return len(self._values)
