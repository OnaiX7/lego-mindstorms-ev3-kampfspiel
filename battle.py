"""Die Kampfregeln für ein 1-gegen-1. Reine Logik: keine Ein-/Ausgabe, keine Hardware."""

import randomness
from config import DAMAGE_VARIANCE, MIN_DAMAGE
from moves import MoveKind


class PlannedAction:
    """Was ein Kämpfer in dieser Runde tun will."""

    def __init__(self, fighter, move):
        self.fighter = fighter
        self.move = move


class ActionResult:
    """Was aus einer geplanten Aktion tatsächlich geworden ist."""

    def __init__(self, action, target, hit, amount):
        self.action = action
        self.target = target  # wer die Wirkung abbekommen hat (bei Heilung der Anwender)
        self.hit = hit
        self.amount = amount  # verursachter Schaden bzw. geheilte HP

    @property
    def target_defeated(self):
        return not self.target.is_alive


class Battle:
    def __init__(self, fighters, rng=randomness):
        self._first, self._second = fighters  # genau zwei Kämpfer
        self._rng = rng

    @property
    def fighters(self):
        return [self._first, self._second]

    def opponent_of(self, fighter):
        return self._second if fighter is self._first else self._first

    def winner(self):
        """Der Kämpfer, der als einziger noch lebt, sonst None."""
        if not self._second.is_alive:
            return self._first
        if not self._first.is_alive:
            return self._second
        return None

    def order_by_speed(self, actions):
        """Schnellster zuerst; bei Gleichstand entscheidet der Zufall."""
        return sorted(actions, key=self._turn_order_key)

    def resolve(self, action):
        if action.move.kind == MoveKind.HEAL:
            return self._resolve_heal(action)
        return self._resolve_attack(action)

    def _turn_order_key(self, action):
        return (-action.fighter.speed, self._rng.randint(0, 99))

    def _resolve_heal(self, action):
        healed = action.fighter.heal(action.move.power)
        return ActionResult(action, action.fighter, True, healed)

    def _resolve_attack(self, action):
        target = self.opponent_of(action.fighter)
        if not self._hits(action.move):
            return ActionResult(action, target, False, 0)
        dealt = target.take_damage(self._roll_damage(action.move.power))
        return ActionResult(action, target, True, dealt)

    def _hits(self, move):
        return self._rng.randint(1, 100) <= move.accuracy

    def _roll_damage(self, power):
        variation = self._rng.randint(-DAMAGE_VARIANCE, DAMAGE_VARIANCE)
        return max(MIN_DAMAGE, power + variation)
