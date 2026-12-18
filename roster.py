"""Alle spielbaren Kämpfer und die Startaufstellung (die roten Kreuze auf der Skizze).

Die Startfelder gehören zum Slot, nicht zum Kämpfer: Slot 0 steht auf dem oberen
Kreuz, Slot 1 auf dem unteren. Beide Roboter werden auf die Feldmitte gestellt
und schauen zum Gegner.

Ohne Angabe spielen auf den EV3 "Rex" und "Volt". Die Webseite lässt außerdem
die 15 Pokémon wählen; ihre Werte stehen unten und lassen sich einfach anpassen.
"""

from board import NORTH, SOUTH
from fighter import Fighter
from moves import get_move

# Startfeld (Spalte, Zeile) und Blickrichtung je Slot
_START = (((1, 1), SOUTH), ((1, 4), NORTH))

DEFAULT_IDS = ("rex", "volt")

# (id, Name, max. HP, Tempo, Felder pro Zug, Attacken)
# Namen ohne Umlaute, wegen der EV3-Schrift.
_ROBOTS = (
    ("rex", "Rex", 100, 10, 3, ("ram", "whirl", "siren", "repair")),
    ("volt", "Volt", 90, 12, 2, ("ram", "laser", "siren", "repair")),
)

# Die Pokémon sind per Simulation ausbalanciert (Computer gegen Computer, alle Paarungen
# auf beiden Seiten): Jedes gewinnt etwa 40-55 % seiner Kämpfe. Alle haben Reparatur und
# drei Angriffe, die zur Art des Pokémon passen. Ausgangspunkt für HP und Tempo waren die
# Basiswerte aus den Spielen; nach dem Balancing weichen sie bewusst davon ab.
_POKEMON = (
    ("bisasam", "Bisasam", 93, 10, 2, ("ram", "laser", "siren", "repair")),
    ("bisaflor", "Bisaflor", 105, 11, 2, ("ram", "whirl", "laser", "repair")),
    ("glumanda", "Glumanda", 79, 12, 2, ("ram", "whirl", "laser", "repair")),
    ("glurak", "Glurak", 86, 12, 3, ("whirl", "laser", "siren", "repair")),
    ("schiggy", "Schiggy", 94, 10, 2, ("ram", "laser", "siren", "repair")),
    ("turtok", "Turtok", 110, 11, 2, ("laser", "siren", "whirl", "repair")),
    ("pikachu", "Pikachu", 90, 10, 2, ("ram", "laser", "siren", "repair")),
    ("nidoking", "Nidoking", 93, 10, 2, ("ram", "laser", "siren", "repair")),
    ("arkani", "Arkani", 81, 12, 3, ("ram", "whirl", "siren", "repair")),
    ("machomei", "Machomei", 110, 11, 2, ("ram", "whirl", "siren", "repair")),
    ("gengar", "Gengar", 83, 12, 3, ("whirl", "siren", "laser", "repair")),
    ("lapras", "Lapras", 94, 10, 2, ("ram", "laser", "siren", "repair")),
    ("relaxo", "Relaxo", 109, 11, 2, ("ram", "whirl", "siren", "repair")),
    ("dragoran", "Dragoran", 107, 11, 2, ("ram", "whirl", "laser", "repair")),
    ("mewtu", "Mewtu", 87, 12, 3, ("laser", "whirl", "siren", "repair")),
)

_BY_ID = {template[0]: template for template in _ROBOTS + _POKEMON}

POKEMON_IDS = tuple(template[0] for template in _POKEMON)


def create_fighters(character_ids=DEFAULT_IDS):
    """Die beiden Kämpfer; `character_ids[slot]` bestimmt, wer auf dem Kreuz des Slots steht."""
    return [create_fighter(slot, character_id) for slot, character_id in enumerate(character_ids)]


def create_fighter(slot, character_id):
    _, name, max_hp, speed, move_points, move_ids = _BY_ID[character_id]
    position, heading = _START[slot]
    moves = [get_move(move_id) for move_id in move_ids]
    return Fighter(slot, name, max_hp, speed, move_points, moves, position, heading)


def start_field(slot):
    return _START[slot][0]
