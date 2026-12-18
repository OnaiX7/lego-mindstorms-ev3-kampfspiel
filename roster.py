"""Die beiden Kämpfer samt Startaufstellung (die roten Kreuze auf der Skizze).

Slot 0 ist der Spielleiter (oberes Kreuz), Slot 1 der Mitspieler (unteres Kreuz).
Beide Roboter werden auf die Feldmitte gestellt und schauen zum Gegner.
"""

from board import NORTH, SOUTH
from fighter import Fighter
from moves import get_move

# (Name, max. HP, Tempo, Felder pro Zug, Attacken, Startfeld (Spalte, Zeile), Blickrichtung)
# Namen ohne Umlaute, wegen der EV3-Schrift.
_TEMPLATES = (
    ("Rex", 100, 10, 3, ("ram", "whirl", "siren", "repair"), (1, 1), SOUTH),
    ("Volt", 90, 12, 2, ("ram", "laser", "siren", "repair"), (1, 4), NORTH),
)


def create_fighters():
    return [_create_fighter(slot) for slot in range(len(_TEMPLATES))]


def _create_fighter(slot):
    name, max_hp, speed, move_points, move_ids, position, heading = _TEMPLATES[slot]
    moves = [get_move(move_id) for move_id in move_ids]
    return Fighter(slot, name, max_hp, speed, move_points, moves, position, heading)
