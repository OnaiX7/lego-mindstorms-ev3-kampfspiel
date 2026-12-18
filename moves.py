"""Katalog aller Fähigkeiten. Neue Fähigkeit = ein weiterer Eintrag in `_CATALOG`."""

from performance import Gesture, Sound


class Pattern:
    """Welche Felder eine Fähigkeit vom Standort des Anwenders aus trifft."""

    MELEE = "melee"  # nur die vier angrenzenden Felder (oben, unten, links, rechts)
    LINE = "line"    # gerade Linie in Zeile oder Spalte, bis `reach` Felder weit
    AREA = "area"    # alle Felder im Umkreis von `reach` Feldern, auch diagonal
    SELF = "self"    # nur der Anwender selbst (Heilung)


class Move:
    def __init__(self, move_id, name, pattern, reach, power, delay, knockback, gesture, sound):
        self.id = move_id
        self.name = name          # Anzeigename (max. ca. 10 Zeichen, ohne Umlaute)
        self.pattern = pattern
        self.reach = reach        # Reichweite in Feldern (bei MELEE und SELF ohne Bedeutung)
        self.power = power        # Schaden bzw. Heilung
        self.delay = delay        # Wie lange der nächste Zug dauert (höher = später dran)
        self.knockback = knockback  # Um wie viele Felder der Gegner weggeschleudert wird
        self.gesture = gesture    # Bewegung des Roboters
        self.sound = sound        # Sound des Roboters

    @property
    def is_heal(self):
        return self.pattern == Pattern.SELF

    def reaches(self, origin, target):
        """Trifft die Fähigkeit vom Feld `origin` aus das Feld `target`?"""
        d_column = abs(target[0] - origin[0])
        d_row = abs(target[1] - origin[1])
        if self.pattern == Pattern.SELF:
            return True
        if self.pattern == Pattern.MELEE:
            return d_column + d_row == 1
        if self.pattern == Pattern.LINE:
            return (d_column == 0 or d_row == 0) and 0 < d_column + d_row <= self.reach
        return max(d_column, d_row) <= self.reach  # AREA


_CATALOG = (
    Move("ram", "Rammen", Pattern.MELEE, 1, 20, 10, 1, Gesture.LUNGE, Sound.CRASH),
    Move("whirl", "Wirbel", Pattern.AREA, 1, 24, 14, 0, Gesture.SPIN, Sound.WHIRR),
    Move("siren", "Sirene", Pattern.AREA, 2, 10, 8, 0, Gesture.SHAKE, Sound.SIREN),
    Move("laser", "Laser", Pattern.LINE, 3, 18, 11, 0, Gesture.NONE, Sound.LASER),
    Move("repair", "Reparatur", Pattern.SELF, 0, 25, 12, 0, Gesture.BOW, Sound.REPAIR),
)

MOVES = {move.id: move for move in _CATALOG}


def get_move(move_id):
    return MOVES[move_id]
