"""Die Kampfregeln. Reine Logik: keine Ein-/Ausgabe, keine Hardware."""

import randomness
from config import DAMAGE_VARIANCE, MIN_DAMAGE
from moves import MoveKind


class PlannedAction:
    """Was ein Kämpfer in dieser Runde tun will."""

    def __init__(self, fighter, move, target):
        self.fighter = fighter
        self.move = move
        self.target = target


class ActionResult:
    """Was aus einer geplanten Aktion tatsächlich geworden ist."""

    def __init__(self, action, target, hit, amount):
        self.action = action
        self.target = target  # None, wenn kein Ziel mehr übrig war
        self.hit = hit
        self.amount = amount  # verursachter Schaden bzw. geheilte HP

    @property
    def target_defeated(self):
        return self.target is not None and not self.target.is_alive


class Battle:
    def __init__(self, fighters, rng=randomness):
        self._fighters = fighters
        self._rng = rng

    # --- Abfragen ---------------------------------------------------------

    def living_fighters(self):
        return [fighter for fighter in self._fighters if fighter.is_alive]

    def living_enemies_of(self, fighter):
        return [other for other in self.living_fighters() if other.team != fighter.team]

    def winning_team(self):
        """Das Team, das als einziges noch Kämpfer hat, sonst None."""
        alive_teams = []
        for fighter in self.living_fighters():
            if fighter.team not in alive_teams:
                alive_teams.append(fighter.team)
        return alive_teams[0] if len(alive_teams) == 1 else None

    # --- Rundenablauf -----------------------------------------------------

    def order_by_speed(self, actions):
        """Schnellste zuerst; bei Gleichstand entscheidet der Zufall."""
        return sorted(actions, key=self._turn_order_key)

    def resolve(self, action):
        if action.move.kind == MoveKind.HEAL:
            return self._resolve_heal(action)
        return self._resolve_attack(action)

    # --- Details ----------------------------------------------------------

    def _turn_order_key(self, action):
        return (-action.fighter.speed, self._rng.randint(0, 99))

    def _resolve_heal(self, action):
        healed = action.fighter.heal(action.move.power)
        return ActionResult(action, action.fighter, True, healed)

    def _resolve_attack(self, action):
        target = self._valid_target(action)
        if target is None:
            return ActionResult(action, None, False, 0)
        if not self._hits(action.move):
            return ActionResult(action, target, False, 0)
        dealt = target.take_damage(self._roll_damage(action.move.power))
        return ActionResult(action, target, True, dealt)

    def _valid_target(self, action):
        """Das gewählte Ziel, oder - falls schon besiegt - der nächste lebende Gegner."""
        if action.target.is_alive:
            return action.target
        enemies = self.living_enemies_of(action.fighter)
        return enemies[0] if enemies else None

    def _hits(self, move):
        return self._rng.randint(1, 100) <= move.accuracy

    def _roll_damage(self, power):
        variation = self._rng.randint(-DAMAGE_VARIANCE, DAMAGE_VARIANCE)
        return max(MIN_DAMAGE, power + variation)
