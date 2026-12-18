"""Nachrichtenformat zwischen Spielleiter und Mitspieler-EV3 (JSON-Text).

Anfrage (Topic "commands"):
    {"session": 4711, "seq": 3, "command": "status", "args": [...]}
Antwort (Topic "replies"):
    {"session": 4711, "seq": 3, "value": "ok"}

`session` kennzeichnet einen Spieldurchlauf, `seq` zählt die Anfragen darin
hoch. Zusammen machen sie jede Nachricht eindeutig und erlauben, doppelt oder
veraltet zugestellte Nachrichten zu ignorieren.
"""

import json

REPLY_OK = "ok"


class Command:
    PING = "ping"
    STATUS = "status"
    CHOOSE_DESTINATION = "choose_destination"
    CHOOSE_MOVE = "choose_move"
    WALK = "walk"
    TURN = "turn"
    PERFORM = "perform"
    RESULT = "result"
    END = "end"


class LinkError(Exception):
    """Die Verbindung (zum Broker oder zum Mitspieler) ist ausgefallen."""


class PlayerTimeout(LinkError):
    """Der Mitspieler hat nicht rechtzeitig geantwortet."""


class Request:
    def __init__(self, session, seq, command, args):
        self.session = session
        self.seq = seq
        self.command = command
        self.args = args


class Reply:
    def __init__(self, session, seq, value):
        self.session = session
        self.seq = seq
        self.value = value


_REQUEST_FIELDS = ("session", "seq", "command", "args")
_REPLY_FIELDS = ("session", "seq", "value")


def encode_request(session, seq, command, args):
    return json.dumps({"session": session, "seq": seq, "command": command, "args": list(args)})


def decode_request(text):
    data = _load(text, _REQUEST_FIELDS)
    if data is None or not isinstance(data["args"], list):
        return None
    return Request(data["session"], data["seq"], data["command"], data["args"])


def encode_reply(session, seq, value):
    return json.dumps({"session": session, "seq": seq, "value": value})


def decode_reply(text):
    data = _load(text, _REPLY_FIELDS)
    if data is None:
        return None
    return Reply(data["session"], data["seq"], data["value"])


def _load(text, required_fields):
    """Liest JSON und liefert das Dict, wenn es alle Pflichtfelder hat, sonst None."""
    if not text:
        return None
    try:
        data = json.loads(text)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    for name in required_fields:
        if name not in data:
            return None
    return data
