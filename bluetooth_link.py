"""Bluetooth-Verbindung über Pybricks-Mailboxen.

Zwei Mailboxen: "commands" (Spielleiter -> Mitspieler) und "replies"
(Mitspieler -> Spielleiter). Beide Seiten fragen die Mailbox regelmäßig ab
(Polling) und erkennen Nachrichten an ihrer laufenden Nummer. So gibt es
Timeouts, und veraltete Nachrichten werden ignoriert.
"""

from pybricks.messaging import BluetoothMailboxClient, BluetoothMailboxServer, TextMailbox
from pybricks.tools import StopWatch, wait

from config import COMMAND_MAILBOX, CONNECT_RETRY_MS, END_GRACE_MS, POLL_INTERVAL_MS, REPLY_MAILBOX
from protocol import (
    BROADCAST,
    Command,
    LinkError,
    decode_reply,
    decode_request,
    encode_reply,
    encode_request,
)


class HostLink:
    """Seite des Spielleiters. Sendet Befehle an Mitspieler und wartet auf Antworten."""

    def __init__(self, client_count):
        self._client_count = client_count
        self._server = BluetoothMailboxServer()
        # Mailboxen müssen VOR dem Verbindungsaufbau angelegt werden.
        self._commands = TextMailbox(COMMAND_MAILBOX, self._server)
        self._replies = TextMailbox(REPLY_MAILBOX, self._server)
        self._next_seq = 1

    def wait_for_clients(self):
        self._server.wait_for_connection(self._client_count)

    def call(self, slot, command, args, timeout_ms):
        """Sendet einen Befehl an `slot` und liefert den Antworttext."""
        seq = self._take_seq()
        self._commands.send(encode_request(seq, slot, command, args))
        return self._wait_for_reply(seq, slot, timeout_ms)

    def broadcast_end(self):
        """Sagt allen Mitspielern, dass das Spiel vorbei ist."""
        self._commands.send(encode_request(self._take_seq(), BROADCAST, Command.END, []))
        wait(END_GRACE_MS)

    def _take_seq(self):
        seq = self._next_seq
        self._next_seq += 1
        return seq

    def _wait_for_reply(self, seq, slot, timeout_ms):
        clock = StopWatch()
        while clock.time() < timeout_ms:
            reply = decode_reply(self._replies.read())
            if reply is not None and reply.seq == seq and reply.slot == str(slot):
                return reply.value
            wait(POLL_INTERVAL_MS)
        raise LinkError("Spieler {} antwortet nicht".format(slot + 1))


class ClientLink:
    """Seite eines Mitspielers. Wartet auf Befehle für den eigenen Slot."""

    def __init__(self, slot):
        self._slot = slot
        self._client = BluetoothMailboxClient()
        self._commands = TextMailbox(COMMAND_MAILBOX, self._client)
        self._replies = TextMailbox(REPLY_MAILBOX, self._client)
        self._last_seq = 0

    def connect(self, host_name):
        """Versucht so lange, bis der Spielleiter erreichbar ist."""
        while True:
            try:
                self._client.connect(host_name)
                return
            except OSError:
                wait(CONNECT_RETRY_MS)

    def wait_for_request(self):
        while True:
            request = decode_request(self._commands.read())
            if request is not None and request.seq != self._last_seq and request.is_addressed_to(self._slot):
                self._last_seq = request.seq
                return request
            wait(POLL_INTERVAL_MS)

    def reply(self, request, value):
        self._replies.send(encode_reply(request.seq, self._slot, value))
