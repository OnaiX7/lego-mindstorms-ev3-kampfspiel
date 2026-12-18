"""Der Computergegner: ein "Körper" ohne Hardware, der laufen und Fähigkeiten wählen kann.

Strategie (bewusst einfach, Zahlen unten anpassbar):
- Ist der Kämpfer angeschlagen, heilt er meistens und bleibt dafür stehen.
- Sonst läuft er auf das erreichbare Feld, von dem aus er den meisten Schaden
  anrichten kann (ein möglicher Todesstoß zählt besonders). Bei Gleichstand
  nimmt er das Feld, das dem Gegner am nächsten ist, er rückt also vor.
- Dort wählt er meistens die stärkste einsetzbare Fähigkeit, ab und zu eine
  zufällige, damit er nicht berechenbar wird. Gibt es keine, wartet er.
"""

import board
import randomness
from config import COMPUTER_ACTION_PAUSE_MS
from fighter_body import FighterBody

_LOW_HP_PERCENT = 35  # darunter gilt der Kämpfer als angeschlagen
_HEAL_CHANCE = 70     # Prozent: so oft heilt er, wenn er angeschlagen ist
_SMART_CHANCE = 75    # Prozent: so oft wählt er die stärkste Fähigkeit
_KILL_BONUS = 100     # Bewertungsbonus für eine Fähigkeit, die den Gegner besiegt


class ComputerBody(FighterBody):
    def __init__(self, fighter, battle, pause, rng=randomness):
        """`pause(ms)` lässt den Computer "handeln", z. B. pybricks.tools.wait."""
        self._fighter = fighter
        self._battle = battle
        self._pause = pause
        self._rng = rng
        self._heals_this_turn = False

    def choose_destination(self, own, enemy, allowed):
        self._heals_this_turn = self._is_hurt() and self._chance(_HEAL_CHANCE)
        if self._heals_this_turn:
            return own
        return max(allowed, key=self._field_value)

    def choose_move(self, move_names):
        usable = self._battle.usable_moves(self._fighter)
        index = self._heal_index(usable) if self._heals_this_turn else self._attack_index(usable)
        return len(usable) if index is None else index  # len(usable) = "Warten"

    def walk(self, legs):
        self._pause(COMPUTER_ACTION_PAUSE_MS)  # ohne Roboter ersetzt eine Pause das Laufen

    def turn(self, degrees):
        pass

    def perform(self, move_id):
        self._pause(COMPUTER_ACTION_PAUSE_MS)

    def show_status(self, view):
        pass  # Der Computer hat kein Display

    def show_result(self, has_won):
        pass

    def _heal_index(self, usable):
        for index, move in enumerate(usable):
            if move.is_heal:
                return index
        return None

    def _attack_index(self, usable):
        attacks = [index for index, move in enumerate(usable) if not move.is_heal]
        if not attacks:
            return None
        if self._chance(_SMART_CHANCE):
            return max(attacks, key=lambda index: self._attack_value(usable[index]))
        return attacks[self._rng.randint(0, len(attacks) - 1)]

    def _field_value(self, field):
        """Wie gut ist ein Zielfeld: (bester möglicher Schaden, Nähe zum Gegner)."""
        enemy = self._battle.opponent_of(self._fighter)
        values = [
            self._attack_value(move)
            for move in self._battle.usable_moves(self._fighter, field)
            if not move.is_heal
        ]
        best_attack = max(values) if values else 0
        return (best_attack, -board.distance(field, enemy.position))

    def _attack_value(self, move):
        enemy = self._battle.opponent_of(self._fighter)
        return move.power + (_KILL_BONUS if move.power >= enemy.hp else 0)

    def _is_hurt(self):
        return self._fighter.hp * 100 < self._fighter.max_hp * _LOW_HP_PERCENT

    def _chance(self, percent):
        return self._rng.randint(1, 100) <= percent
