"""Körper des Mitspieler-Kämpfers auf dem anderen EV3 (Spielleiter-Seite)."""

from config import CHOICE_TIMEOUT_MS, PING_TIMEOUT_MS, REPLY_TIMEOUT_MS, WALK_TIMEOUT_MS
from fighter_body import FighterBody
from protocol import REPLY_ERROR_PREFIX, Command, LinkError


class RemoteBody(FighterBody):
    """Übersetzt Methodenaufrufe in MQTT-Befehle und wartet auf die Antwort."""

    def __init__(self, link):
        self._link = link

    def ping(self):
        self._call(Command.PING, [], PING_TIMEOUT_MS)

    def show_status(self, view):
        self._call(Command.STATUS, view.to_args())

    def choose_destination(self, own, enemy, allowed):
        args = [list(own), list(enemy), [list(field) for field in allowed]]
        return tuple(self._call(Command.CHOOSE_DESTINATION, args, CHOICE_TIMEOUT_MS))

    def choose_move(self, move_names):
        return int(self._call(Command.CHOOSE_MOVE, move_names, CHOICE_TIMEOUT_MS))

    def walk(self, legs):
        self._call(Command.WALK, [legs], WALK_TIMEOUT_MS)

    def turn(self, degrees):
        self._call(Command.TURN, [degrees], WALK_TIMEOUT_MS)

    def perform(self, move_id):
        self._call(Command.PERFORM, [move_id])

    def show_result(self, has_won):
        self._call(Command.RESULT, [has_won])

    def _call(self, command, args, timeout_ms=REPLY_TIMEOUT_MS):
        value = self._link.call(command, args, timeout_ms)
        if isinstance(value, str) and value.startswith(REPLY_ERROR_PREFIX):
            raise LinkError("Der Roboter meldet: " + value)
        return value
