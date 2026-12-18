"""Katalog aller Attacken. Neue Attacke = ein weiterer Eintrag in `_CATALOG`."""

from performance import Gesture, Sound


class MoveKind:
    DAMAGE = "damage"  # verletzt einen Gegner
    HEAL = "heal"      # heilt den Anwender selbst


class Move:
    def __init__(self, move_id, name, kind, power, accuracy, gesture, sound):
        self.id = move_id
        self.name = name          # Anzeigename (max. ca. 10 Zeichen, ohne Umlaute)
        self.kind = kind
        self.power = power        # Schaden bzw. Heilung
        self.accuracy = accuracy  # Trefferchance in Prozent
        self.gesture = gesture    # Bewegung des Roboters
        self.sound = sound        # Sound des Roboters


_CATALOG = (
    Move("ram", "Rammen", MoveKind.DAMAGE, 20, 100, Gesture.LUNGE, Sound.CRASH),
    Move("whirl", "Wirbel", MoveKind.DAMAGE, 32, 70, Gesture.SPIN, Sound.WHIRR),
    Move("siren", "Sirene", MoveKind.DAMAGE, 14, 95, Gesture.SHAKE, Sound.SIREN),
    Move("laser", "Laser", MoveKind.DAMAGE, 26, 85, Gesture.NONE, Sound.LASER),
    Move("repair", "Reparatur", MoveKind.HEAL, 25, 100, Gesture.BOW, Sound.REPAIR),
)

MOVES = {move.id: move for move in _CATALOG}


def get_move(move_id):
    return MOVES[move_id]
