"""Nachrichtenformat zwischen Spielleiter und Mitspieler-EV3 (reiner Text).

Anfrage:  "<seq>;<slot>;<befehl>;<arg1>;<arg2>..."
Antwort:  "<seq>;<slot>;<wert>"

`seq` zählt die Anfragen hoch und macht jede Nachricht eindeutig. `slot` ist
der Empfänger bzw. Absender; BROADCAST richtet sich an alle EV3.
"""

FIELD_SEPARATOR = ";"
BROADCAST = "*"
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
    """Die Verbindung zu einem Mitspieler ist ausgefallen."""


class Request:
    def __init__(self, seq, slot, command, args):
        self.seq = seq
        self.slot = slot  # Text: Slot-Nummer oder BROADCAST
        self.command = command
        self.args = args

    def is_addressed_to(self, slot):
        return self.slot == BROADCAST or self.slot == str(slot)


class Reply:
    def __init__(self, seq, slot, value):
        self.seq = seq
        self.slot = slot
        self.value = value


def encode_request(seq, slot, command, args):
    return _join([seq, slot, command] + list(args))


def decode_request(text):
    fields = _split(text, minimum=3)
    if fields is None:
        return None
    seq = _parse_int(fields[0])
    if seq is None:
        return None
    return Request(seq, fields[1], fields[2], fields[3:])


def encode_reply(seq, slot, value):
    return _join([seq, slot, value])


def decode_reply(text):
    fields = _split(text, minimum=3)
    if fields is None:
        return None
    seq = _parse_int(fields[0])
    if seq is None:
        return None
    return Reply(seq, fields[1], fields[2])


def _join(fields):
    # Ein ';' im Inhalt würde das Format zerstören, daher wird es ersetzt.
    return FIELD_SEPARATOR.join([str(field).replace(FIELD_SEPARATOR, ",") for field in fields])


def _split(text, minimum):
    if not text:
        return None
    fields = text.split(FIELD_SEPARATOR)
    return fields if len(fields) >= minimum else None


def _parse_int(text):
    try:
        return int(text)
    except ValueError:
        return None
