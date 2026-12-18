"""Mitspieler-Seite: nimmt Befehle des Spielleiters an und steuert den lokalen Körper."""

from protocol import REPLY_OK, Command
from status_view import status_from_args


class BodyServer:
    def __init__(self, body):
        self._body = body
        self._handlers = {
            Command.PING: self._handle_ping,
            Command.STATUS: self._handle_status,
            Command.CHOOSE_DESTINATION: self._handle_choose_destination,
            Command.CHOOSE_MOVE: self._handle_choose_move,
            Command.WALK: self._handle_walk,
            Command.TURN: self._handle_turn,
            Command.PERFORM: self._handle_perform,
            Command.RESULT: self._handle_result,
        }

    def serve(self, link, on_request=None):
        """Bearbeitet Anfragen, bis der Spielleiter das Spiel beendet.

        `on_request(request)` wird vor jeder Bearbeitung aufgerufen (z. B. zur Anzeige am Bildschirm).
        """
        while True:
            request = link.wait_for_request()
            if on_request is not None:
                on_request(request)
            if request.command == Command.END:
                return
            link.reply(request, self.handle(request))

    def handle(self, request):
        """Führt einen Befehl aus und liefert den Antwortwert."""
        handler = self._handlers.get(request.command)
        if handler is None:
            return "unknown_command"
        return handler(request.args)

    def _handle_ping(self, args):
        return REPLY_OK

    def _handle_status(self, args):
        self._body.show_status(status_from_args(args))
        return REPLY_OK

    def _handle_choose_destination(self, args):
        own, enemy, allowed = args
        field = self._body.choose_destination(
            tuple(own), tuple(enemy), [tuple(field) for field in allowed]
        )
        return list(field)

    def _handle_choose_move(self, args):
        return self._body.choose_move(args)

    def _handle_walk(self, args):
        self._body.walk(args[0])
        return REPLY_OK

    def _handle_turn(self, args):
        self._body.turn(args[0])
        return REPLY_OK

    def _handle_perform(self, args):
        self._body.perform(args[0])
        return REPLY_OK

    def _handle_result(self, args):
        self._body.show_result(bool(args[0]))
        return REPLY_OK
