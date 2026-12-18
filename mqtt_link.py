"""WLAN-Verbindung über einen MQTT-Broker (umqtt.simple).

Zwei Topics: "commands" (Spielleiter -> Mitspieler) und "replies"
(Mitspieler -> Spielleiter). umqtt ruft beim Empfang einen Callback auf; der
legt die Nachricht nur in einen Posteingang. Die Link-Klassen fragen diesen
regelmäßig ab (Polling). Dadurch gibt es Timeouts, und Nachrichten werden
über `session` + `seq` zugeordnet. Mit QoS 1 kann eine Nachricht doppelt
ankommen; auch das fangen `session` + `seq` ab.

WLAN selbst richtet das Betriebssystem des EV3 ein (WLAN-Stick, Menü
"Wireless and Networks"), nicht dieses Programm.
"""

from umqtt.simple import MQTTClient, MQTTException
from pybricks.tools import StopWatch, wait

import randomness
from config import (
    COMMAND_TOPIC,
    MQTT_BROKER_IP,
    MQTT_BROKER_PORT,
    MQTT_PASSWORD,
    MQTT_USERNAME,
    POLL_INTERVAL_MS,
    REPLY_TOPIC,
)
from protocol import (
    ALL,
    Command,
    LinkError,
    PlayerTimeout,
    decode_reply,
    decode_request,
    encode_reply,
    encode_request,
)

_HOST_CLIENT_ID = "ev3-kampfspiel-host"
_QOS_AT_LEAST_ONCE = 1


class MqttChannel:
    """Eine MQTT-Verbindung: sendet auf einem Topic, empfängt von einem anderen."""

    def __init__(self, client_id, publish_topic, subscribe_topic):
        self._client = MQTTClient(
            client_id,
            MQTT_BROKER_IP,
            MQTT_BROKER_PORT,
            user=MQTT_USERNAME,
            password=MQTT_PASSWORD,
        )
        self._client.set_callback(self._on_message)
        self._publish_topic = publish_topic
        self._subscribe_topic = subscribe_topic
        self._inbox = []

    def connect(self):
        try:
            self._client.connect()
            self._client.subscribe(self._subscribe_topic, qos=_QOS_AT_LEAST_ONCE)
        except (OSError, MQTTException) as error:
            print("MQTT-Fehler beim Verbinden:", error)
            raise LinkError("MQTT-Broker nicht erreichbar")

    def send(self, text):
        try:
            self._client.publish(self._publish_topic, text, qos=_QOS_AT_LEAST_ONCE)
        except (OSError, MQTTException) as error:
            print("MQTT-Fehler beim Senden:", error)
            raise LinkError("MQTT-Verbindung verloren")

    def receive(self):
        """Liefert die nächste empfangene Nachricht als Text, oder None wenn keine da ist."""
        if not self._inbox:
            self._fetch_pending_message()
        return self._inbox.pop(0) if self._inbox else None

    def disconnect(self):
        try:
            self._client.disconnect()
        except (OSError, MQTTException):
            pass  # Beim Aufräumen ist eine bereits getrennte Verbindung kein Problem

    def _fetch_pending_message(self):
        try:
            self._client.check_msg()  # nicht blockierend
        except (OSError, MQTTException) as error:
            print("MQTT-Fehler beim Empfangen:", error)
            raise LinkError("MQTT-Verbindung verloren")

    def _on_message(self, topic, message):
        self._inbox.append(message.decode())


class HostLink:
    """Seite des Spielleiters. Sendet Befehle an Mitspieler und wartet auf Antworten."""

    def __init__(self):
        self._channel = MqttChannel(_HOST_CLIENT_ID, COMMAND_TOPIC, REPLY_TOPIC)
        self._session = randomness.randint(1, 999999)
        self._next_seq = 1

    def connect(self):
        self._channel.connect()

    def call(self, slot, command, args, timeout_ms):
        """Sendet einen Befehl an `slot` und liefert den Wert der Antwort."""
        seq = self._take_seq()
        self._channel.send(encode_request(self._session, seq, slot, command, args))
        return self._wait_for_reply(seq, slot, timeout_ms)

    def broadcast_end(self):
        """Sagt allen Mitspielern, dass das Spiel vorbei ist (nur ein Versuch)."""
        try:
            self._channel.send(encode_request(self._session, self._take_seq(), ALL, Command.END, []))
        except LinkError:
            pass  # Das Spiel ist ohnehin zu Ende; Mitspieler beenden sich dann per Hand

    def disconnect(self):
        self._channel.disconnect()

    def _take_seq(self):
        seq = self._next_seq
        self._next_seq += 1
        return seq

    def _wait_for_reply(self, seq, slot, timeout_ms):
        clock = StopWatch()
        while clock.time() < timeout_ms:
            text = self._channel.receive()
            if text is None:
                wait(POLL_INTERVAL_MS)
                continue
            reply = decode_reply(text)
            if reply is not None and self._is_answer(reply, seq, slot):
                return reply.value
        raise PlayerTimeout("Spieler {} antwortet nicht".format(slot + 1))

    def _is_answer(self, reply, seq, slot):
        return reply.session == self._session and reply.seq == seq and reply.sender == slot


class ClientLink:
    """Seite eines Mitspielers. Wartet auf Befehle für den eigenen Slot."""

    def __init__(self, slot):
        self._slot = slot
        client_id = "ev3-kampfspiel-spieler{}".format(slot + 1)
        self._channel = MqttChannel(client_id, REPLY_TOPIC, COMMAND_TOPIC)
        self._session = None
        self._last_seq = 0

    def connect(self):
        self._channel.connect()

    def wait_for_request(self):
        """Blockiert, bis ein neuer, an diesen Slot gerichteter Befehl eintrifft."""
        while True:
            text = self._channel.receive()
            if text is None:
                wait(POLL_INTERVAL_MS)
                continue
            request = decode_request(text)
            if request is not None and self._accept(request):
                return request

    def reply(self, request, value):
        self._channel.send(encode_reply(request.session, request.seq, self._slot, value))

    def disconnect(self):
        self._channel.disconnect()

    def _accept(self, request):
        """Nimmt nur Befehle an, die für uns bestimmt sind und noch nicht bearbeitet wurden."""
        if not request.is_addressed_to(self._slot):
            return False
        if request.session != self._session:  # neuer Spieldurchlauf
            self._session = request.session
            self._last_seq = 0
        if request.seq <= self._last_seq:  # Duplikat oder veraltet
            return False
        self._last_seq = request.seq
        return True
