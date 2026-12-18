"""Nachrichtenformat zwischen Spielleiter und Mitspieler-EV3 (JSON-Text).

Anfrage (Topic "commands"):
    {"session": 4711, "seq": 3, "receiver": 2, "command": "status", "args": [...]}
Antwort (Topic "replies"):
    {"session": 4711, "seq": 3, "sender": 2, "value": "ok"}

`session` kennzeichnet einen Spieldurchlauf, `seq` zählt die Anfragen darin
hoch. Zusammen machen sie jede Nachricht eindeutig und erlauben, doppelt oder
veraltet zugestellte Nachrichten zu ignorieren. `receiver` ist ein Slot oder
ALL (= alle EV3).
"""

import json

ALL = "all"
REPLY_OK = "ok"


class Command:
    PING = "ping"
    STATUS = "status"
    CHOOSE_MOVE = "choose_move"
    CHOOSE_TARGET = "choose_target"
    PERFORM = "perform"
    RESULT = "result"
    END = "end"


class LinkError(Exception):
    """Die Verbindung (zum Broker oder zu einem Mitspieler) ist ausgefallen."""


class PlayerTimeout(LinkError):
    """Ein Mitspieler hat nicht rechtzeitig geantwortet."""


class Request:
    def __init__(self, session, seq, receiver, command, args):
        self.session = session
        self.seq = seq
        self.receiver = receiver
        self.command = command
        self.args = args

    def is_addressed_to(self, slot):
        return self.receiver == ALL or self.receiver == slot


class Reply:
    def __init__(self, session, seq, sender, value):
        self.session = session
        self.seq = seq
        self.sender = sender
        self.value = value


_REQUEST_FIELDS = ("session", "seq", "receiver", "command", "args")
_REPLY_FIELDS = ("session", "seq", "sender", "value")


def encode_request(session, seq, receiver, command, args):
    return json.dumps({
        "session": session,
        "seq": seq,
        "receiver": receiver,
        "command": command,
        "args": list(args),
    })


def decode_request(text):
    data = _load(text, _REQUEST_FIELDS)
    if data is None or not isinstance(data["args"], list):
        return None
    return Request(data["session"], data["seq"], data["receiver"], data["command"], data["args"])


def encode_reply(session, seq, sender, value):
    return json.dumps({"session": session, "seq": seq, "sender": sender, "value": value})


def decode_reply(text):
    data = _load(text, _REPLY_FIELDS)
    if data is None:
        return None
    return Reply(data["session"], data["seq"], data["sender"], data["value"])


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
