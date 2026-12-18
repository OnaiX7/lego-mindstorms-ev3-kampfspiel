"""Körper eines Kämpfers auf einem anderen EV3 (Spielleiter-Seite)."""

from config import CHOICE_TIMEOUT_MS, PING_TIMEOUT_MS, REPLY_TIMEOUT_MS
from fighter_body import FighterBody
from protocol import Command


class RemoteBody(FighterBody):
    """Übersetzt Methodenaufrufe in Bluetooth-Befehle und wartet auf die Antwort."""

    def __init__(self, link, slot):
        self._link = link
        self._slot = slot

    def ping(self):
        self._call(Command.PING, [], PING_TIMEOUT_MS)

    def show_status(self, name, hp, max_hp, action_text):
        self._call(Command.STATUS, [name, hp, max_hp, action_text])

    def choose_move(self, move_names):
        return int(self._call(Command.CHOOSE_MOVE, move_names, CHOICE_TIMEOUT_MS))

    def choose_target(self, target_names):
        return int(self._call(Command.CHOOSE_TARGET, target_names, CHOICE_TIMEOUT_MS))

    def perform(self, move_id):
        self._call(Command.PERFORM, [move_id])

    def show_result(self, has_won):
        self._call(Command.RESULT, [1 if has_won else 0])

    def _call(self, command, args, timeout_ms=REPLY_TIMEOUT_MS):
        return self._link.call(self._slot, command, args, timeout_ms)
