"""Die beiden Kämpfer: Slot 0 ist der Spielleiter, Slot 1 der Mitspieler."""

from fighter import Fighter
from moves import get_move

# (Name, max. HP, Tempo, Attacken) -- Namen ohne Umlaute, wegen der EV3-Schrift
_TEMPLATES = (
    ("Rex", 100, 12, ("ram", "whirl", "siren", "repair")),
    ("Volt", 90, 18, ("ram", "laser", "siren", "repair")),
)


def create_fighters():
    return [_create_fighter(slot) for slot in range(len(_TEMPLATES))]


def _create_fighter(slot):
    name, max_hp, speed, move_ids = _TEMPLATES[slot]
    moves = [get_move(move_id) for move_id in move_ids]
    return Fighter(slot, name, max_hp, speed, moves)
