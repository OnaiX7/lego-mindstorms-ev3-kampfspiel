"""Mitspieler-Seite: nimmt Befehle des Spielleiters an und steuert den lokalen Körper."""

from protocol import REPLY_OK, Command


class BodyServer:
    def __init__(self, body):
        self._body = body
        self._handlers = {
            Command.PING: self._handle_ping,
            Command.STATUS: self._handle_status,
            Command.CHOOSE_MOVE: self._handle_choose_move,
            Command.CHOOSE_TARGET: self._handle_choose_target,
            Command.PERFORM: self._handle_perform,
            Command.RESULT: self._handle_result,
        }

    def serve(self, link):
        """Bearbeitet Anfragen, bis der Spielleiter das Spiel beendet."""
        while True:
            request = link.wait_for_request()
            if request.command == Command.END:
                return
            link.reply(request, self.handle(request))

    def handle(self, request):
        """Führt einen Befehl aus und liefert den Antworttext."""
        handler = self._handlers.get(request.command)
        if handler is None:
            return "unknown_command"
        return handler(request.args)

    def _handle_ping(self, args):
        return REPLY_OK

    def _handle_status(self, args):
        name, hp, max_hp, action_text = args
        self._body.show_status(name, int(hp), int(max_hp), action_text)
        return REPLY_OK

    def _handle_choose_move(self, args):
        return str(self._body.choose_move(args))

    def _handle_choose_target(self, args):
        return str(self._body.choose_target(args))

    def _handle_perform(self, args):
        self._body.perform(args[0])
        return REPLY_OK

    def _handle_result(self, args):
        self._body.show_result(args[0] == "1")
        return REPLY_OK
