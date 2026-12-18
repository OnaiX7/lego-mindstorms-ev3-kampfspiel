"""Ersatz für HostLink am PC: leitet Befehle direkt an einen BodyServer weiter.

Die Nachrichten laufen dabei durch das echte JSON-Protokoll (encode/decode),
so dass auch dieser Teil ohne EV3 und ohne Broker getestet werden kann.
"""

from protocol import decode_reply, decode_request, encode_reply, encode_request

_SESSION = 1


class LoopbackLink:
    def __init__(self, server):
        self._server = server
        self._next_seq = 1

    def call(self, command, args, timeout_ms):
        seq = self._next_seq
        self._next_seq += 1
        request = decode_request(encode_request(_SESSION, seq, command, args))
        return decode_reply(encode_reply(_SESSION, seq, self._server.handle(request))).value
