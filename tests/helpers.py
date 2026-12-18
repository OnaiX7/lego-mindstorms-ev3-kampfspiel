"""Gemeinsame Hilfsmittel für Tests."""

from fighter_body import FighterBody
from roster import create_fighters


class ScriptedRng:
    """Liefert vorgegebene Zufallswerte in fester Reihenfolge."""

    def __init__(self, *values):
        self._values = list(values)

    def randint(self, low, high):
        return self._values.pop(0)

    @property
    def unused(self):
        return len(self._values)


class ScriptExhausted(Exception):
    """Das Drehbuch eines ScriptedBody ist zu Ende, das Spiel läuft aber weiter."""


class ScriptedBody(FighterBody):
    """Antwortet nach Drehbuch und merkt sich alle Aufrufe."""

    def __init__(self, destinations=(), moves=()):
        self._destinations = list(destinations)
        self._moves = list(moves)
        self.calls = []
        self.statuses = []

    def show_status(self, view):
        self.statuses.append(view)

    def choose_destination(self, own, enemy, allowed):
        if not self._destinations:
            raise ScriptExhausted()
        destination = self._destinations.pop(0)
        self.calls.append(("destination", own, enemy, list(allowed), destination))
        return destination

    def choose_move(self, move_names):
        if not self._moves:
            raise ScriptExhausted()
        index = self._moves.pop(0)
        self.calls.append(("move", list(move_names), index))
        return index

    def walk(self, legs):
        self.calls.append(("walk", legs))

    def turn(self, degrees):
        self.calls.append(("turn", degrees))

    def perform(self, move_id):
        self.calls.append(("perform", move_id))

    def show_result(self, has_won):
        self.calls.append(("result", has_won))


def fighters_at(rex_position=None, volt_position=None):
    """Die beiden Kämpfer, optional auf andere Felder gestellt."""
    rex, volt = create_fighters()
    if rex_position is not None:
        rex.position = rex_position
    if volt_position is not None:
        volt.position = volt_position
    return rex, volt
