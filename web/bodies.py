"""Die Körper der Kämpfer für den Kampf über die Webseite.

Ein Kämpfer besteht hier aus drei Teilen, die das Spiel nicht unterscheiden muss:
- dem Entscheider: ein Mensch an der Webseite (`HumanController`) oder der Computer,
- dem Hub, der der Webseite zeigt, was passiert,
- optional einem echten Roboter (`RemoteBody` über MQTT). Ohne Roboter läuft der
  Kampf virtuell: die Webseite zeigt alles an, und kurze Pausen ersetzen die Fahrt.
"""

from fighter_body import FighterBody
from web.patterns import affected_fields

# Dauer der Animationen ohne Roboter (Millisekunden); passend zu style.css
VIRTUAL_WALK_MS = 520   # je Feld
VIRTUAL_TURN_MS = 250
VIRTUAL_PERFORM_MS = 1000
THINK_MS = 1100         # So lange "überlegt" der Computer


class HumanController:
    """Lässt einen Menschen über die Webseite entscheiden."""

    is_human = True

    def __init__(self, hub, battle, slot):
        self._hub = hub
        self._battle = battle
        self._slot = slot

    def choose_destination(self, own, enemy, allowed):
        fighter = self._battle.fighters[self._slot]
        allowed_set = set(tuple(field) for field in allowed)
        fields = [
            {
                "field": list(field),
                "moves": [move.id for move in self._battle.usable_moves(fighter, field)],
            }
            for field in allowed
        ]
        prompt = {
            "kind": "destination",
            "slot": self._slot,
            "own": list(own),
            "enemy": list(enemy),
            "movePoints": fighter.move_points,
            "fields": fields,
        }

        def validate(value):
            field = _as_field(value)
            if field not in allowed_set:
                raise ValueError("Dieses Feld ist nicht erreichbar.")
            return field

        return self._hub.ask(prompt, validate)

    def choose_move(self, move_names):
        fighter = self._battle.fighters[self._slot]
        usable = self._battle.usable_moves(fighter)
        prompt = {
            "kind": "move",
            "slot": self._slot,
            "moves": [self._describe(fighter, index, move) for index, move in enumerate(usable)],
            "wait": {"index": len(usable), "cost": self._battle.turn_cost(fighter, None)},
        }

        def validate(value):
            if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value < len(move_names):
                raise ValueError("Diese Auswahl gibt es nicht.")
            return value

        return self._hub.ask(prompt, validate)

    def _describe(self, fighter, index, move):
        return {
            "index": index,
            "id": move.id,
            "cost": self._battle.turn_cost(fighter, move),
            "fields": affected_fields(move, fighter.position),
        }


class MatchBody(FighterBody):
    """Ein Kämpfer im Kampf über die Webseite."""

    def __init__(self, slot, hub, controller, robot=None):
        self._slot = slot
        self._hub = hub
        self._controller = controller
        self._robot = robot

    def show_status(self, view):
        if self._robot is not None:
            self._robot.show_status(view)  # Display des EV3

    def choose_destination(self, own, enemy, allowed):
        self._let_computer_think()
        return self._controller.choose_destination(own, enemy, allowed)

    def choose_move(self, move_names):
        self._let_computer_think()
        return self._controller.choose_move(move_names)

    def walk(self, legs):
        self._hub.set_moving(self._slot, True)
        try:
            if self._robot is not None:
                self._robot.walk(legs)
            else:
                self._hub.sleep(VIRTUAL_WALK_MS * len(legs))
        finally:
            self._hub.set_moving(self._slot, False)

    def turn(self, degrees):
        if self._robot is not None:
            self._robot.turn(degrees)
        else:
            self._hub.sleep(VIRTUAL_TURN_MS)

    def perform(self, move_id):
        if self._robot is not None:
            self._robot.perform(move_id)
        else:
            self._hub.sleep(VIRTUAL_PERFORM_MS)

    def show_result(self, has_won):
        if self._robot is not None:
            self._robot.show_result(has_won)

    def _let_computer_think(self):
        if not getattr(self._controller, "is_human", False):
            self._hub.sleep(THINK_MS)


def _as_field(value):
    """Wandelt `[Spalte, Zeile]` aus dem Browser in ein Tupel; ValueError bei Unsinn."""
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError("Ungültiges Feld.")
    if not all(isinstance(part, int) and not isinstance(part, bool) for part in value):
        raise ValueError("Ungültiges Feld.")
    return (value[0], value[1])
