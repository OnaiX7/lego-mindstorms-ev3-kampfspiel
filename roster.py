"""Die Kämpfer-Vorlagen und die Erzeugung der Teams."""

from fighter import Fighter
from moves import get_move

# (Name, max. HP, Tempo, Attacken) -- Namen ohne Umlaute, wegen der EV3-Schrift
_TEMPLATES = (
    ("Rex", 100, 12, ("ram", "whirl", "siren", "repair")),
    ("Volt", 90, 18, ("ram", "laser", "siren", "repair")),
    ("Bruno", 120, 8, ("ram", "whirl", "laser", "repair")),
    ("Zippy", 85, 20, ("whirl", "laser", "siren", "repair")),
)


def create_fighters(team_size):
    """Erzeugt `2 * team_size` Kämpfer; Slot // team_size ergibt das Team."""
    return [_create_fighter(slot, team_size) for slot in range(2 * team_size)]


def _create_fighter(slot, team_size):
    name, max_hp, speed, move_ids = _TEMPLATES[slot]
    moves = [get_move(move_id) for move_id in move_ids]
    return Fighter(slot, slot // team_size, name, max_hp, speed, moves)
