"""Ersatz für HostLink am PC: leitet Befehle direkt an BodyServer-Objekte weiter.

Die Nachrichten laufen dabei durch das echte JSON-Protokoll (encode/decode),
so dass auch dieser Teil ohne EV3 und ohne Broker getestet werden kann.
"""

from protocol import decode_reply, decode_request, encode_reply, encode_request

_SESSION = 1


class LoopbackLink:
    def __init__(self, servers_by_slot):
        self._servers = servers_by_slot
        self._next_seq = 1

    def call(self, slot, command, args, timeout_ms):
        seq = self._next_seq
        self._next_seq += 1
        request = decode_request(encode_request(_SESSION, seq, slot, command, args))
        value = self._servers[slot].handle(request)
        return decode_reply(encode_reply(_SESSION, seq, slot, value)).value
