"""Der Computergegner: ein "Körper" ohne Hardware, der seine Attacken selbst wählt.

Strategie (bewusst einfach, Zahlen unten anpassbar):
- Ist der Kämpfer angeschlagen und kann sich heilen, tut er das meistens.
- Sonst wählt er meistens die Attacke mit dem höchsten zu erwartenden Schaden
  (Stärke x Trefferchance), ab und zu eine zufällige Attacke, damit er
  nicht berechenbar wird.
"""

import randomness
from config import COMPUTER_ACTION_PAUSE_MS
from fighter_body import FighterBody
from moves import MoveKind

_LOW_HP_PERCENT = 35  # darunter gilt der Kämpfer als angeschlagen
_HEAL_CHANCE = 70     # Prozent: so oft heilt er, wenn er angeschlagen ist
_SMART_CHANCE = 75    # Prozent: so oft wählt er die stärkste Attacke


class ComputerBody(FighterBody):
    def __init__(self, fighter, pause, rng=randomness):
        """`pause(ms)` lässt den Computer "handeln", z. B. pybricks.tools.wait."""
        self._fighter = fighter
        self._pause = pause
        self._rng = rng

    def choose_move(self, move_names):
        """Liefert den Index in `fighter.moves` (die Namen werden nicht gebraucht)."""
        heal_index = self._heal_index()
        if heal_index is not None and self._is_hurt() and self._chance(_HEAL_CHANCE):
            return heal_index
        attacks = self._attack_indices()
        if self._chance(_SMART_CHANCE):
            return self._strongest(attacks)
        return attacks[self._rng.randint(0, len(attacks) - 1)]

    def perform(self, move_id):
        self._pause(COMPUTER_ACTION_PAUSE_MS)  # ohne Roboter ersetzt eine Pause die Bewegung

    def show_status(self, name, hp, max_hp, action_text):
        pass  # Der Computer hat kein Display

    def show_result(self, has_won):
        pass

    def _heal_index(self):
        for index, move in enumerate(self._fighter.moves):
            if move.kind == MoveKind.HEAL:
                return index
        return None

    def _attack_indices(self):
        return [index for index, move in enumerate(self._fighter.moves) if move.kind == MoveKind.DAMAGE]

    def _is_hurt(self):
        return self._fighter.hp * 100 < self._fighter.max_hp * _LOW_HP_PERCENT

    def _strongest(self, indices):
        return max(indices, key=lambda index: self._expected_damage(self._fighter.moves[index]))

    def _expected_damage(self, move):
        return move.power * move.accuracy

    def _chance(self, percent):
        return self._rng.randint(1, 100) <= percent
