"""Ersatz für HostLink am PC: leitet Befehle direkt an BodyServer-Objekte weiter.

Die Nachrichten laufen dabei durch das echte Textprotokoll (encode/decode),
so dass auch dieser Teil ohne EV3 getestet werden kann.
"""

from protocol import decode_reply, decode_request, encode_reply, encode_request


class LoopbackLink:
    def __init__(self, servers_by_slot):
        self._servers = servers_by_slot
        self._next_seq = 1

    def call(self, slot, command, args, timeout_ms):
        seq = self._next_seq
        self._next_seq += 1
        request = decode_request(encode_request(seq, slot, command, args))
        reply = decode_reply(encode_reply(seq, slot, self._servers[slot].handle(request)))
        return reply.value
