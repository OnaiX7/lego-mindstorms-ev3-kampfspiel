"""WLAN-Verbindung über einen MQTT-Broker (umqtt.simple).

Pro Roboter zwei Topics: "commands" (Spielleiter bzw. Webseite -> Roboter) und
"replies" (Roboter -> Spielleiter), siehe `config.command_topic(slot)`. umqtt ruft beim Empfang einen Callback auf; der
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
    MQTT_BROKER_IP,
    MQTT_BROKER_PORT,
    MQTT_PASSWORD,
    MQTT_USERNAME,
    POLL_INTERVAL_MS,
    command_topic,
    reply_topic,
)
from protocol import (
    Command,
    LinkError,
    PlayerTimeout,
    decode_reply,
    decode_request,
    encode_reply,
    encode_request,
)

_HOST_CLIENT_ID = "ev3-kampfspiel-spielleiter"
_ROBOT_CLIENT_ID = "ev3-kampfspiel-roboter{}"  # pro Slot verschieden, sonst werfen sich die Clients raus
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
    """Seite des Spielleiters. Sendet Befehle an den Roboter des Kämpfers `slot` und wartet auf Antworten."""

    def __init__(self, slot):
        self._channel = MqttChannel(_HOST_CLIENT_ID, command_topic(slot), reply_topic(slot))
        self._session = randomness.randint(1, 999999)
        self._next_seq = 1

    def connect(self):
        self._channel.connect()

    def call(self, command, args, timeout_ms):
        """Sendet einen Befehl an den Mitspieler und liefert den Wert der Antwort."""
        seq = self._take_seq()
        self._channel.send(encode_request(self._session, seq, command, args))
        return self._wait_for_reply(seq, timeout_ms)

    def send_end(self):
        """Sagt dem Mitspieler, dass das Spiel vorbei ist (nur ein Versuch)."""
        try:
            self._channel.send(encode_request(self._session, self._take_seq(), Command.END, []))
        except LinkError:
            pass  # Das Spiel ist ohnehin zu Ende; der Mitspieler beendet sich dann per Hand

    def disconnect(self):
        self._channel.disconnect()

    def _take_seq(self):
        seq = self._next_seq
        self._next_seq += 1
        return seq

    def _wait_for_reply(self, seq, timeout_ms):
        clock = StopWatch()
        while clock.time() < timeout_ms:
            text = self._channel.receive()
            if text is None:
                wait(POLL_INTERVAL_MS)
                continue
            reply = decode_reply(text)
            if reply is not None and self._is_answer(reply, seq):
                return reply.value
        raise PlayerTimeout("Mitspieler antwortet nicht")

    def _is_answer(self, reply, seq):
        return reply.session == self._session and reply.seq == seq


class ClientLink:
    """Seite des Roboters für den Kämpfer `slot`. Wartet auf Befehle des Spielleiters bzw. der Webseite."""

    def __init__(self, slot):
        self._channel = MqttChannel(_ROBOT_CLIENT_ID.format(slot + 1), reply_topic(slot), command_topic(slot))
        self._session = None
        self._last_seq = 0

    def connect(self):
        self._channel.connect()

    def wait_for_request(self):
        """Blockiert, bis ein neuer Befehl eintrifft."""
        while True:
            text = self._channel.receive()
            if text is None:
                wait(POLL_INTERVAL_MS)
                continue
            request = decode_request(text)
            if request is not None and self._accept(request):
                return request

    def reply(self, request, value):
        self._channel.send(encode_reply(request.session, request.seq, value))

    def disconnect(self):
        self._channel.disconnect()

    def _accept(self, request):
        """Nimmt nur Befehle an, die noch nicht bearbeitet wurden."""
        if request.session != self._session:  # neuer Spieldurchlauf
            self._session = request.session
            self._last_seq = 0
        if request.seq <= self._last_seq:  # Duplikat oder veraltet
            return False
        self._last_seq = request.seq
        return True
