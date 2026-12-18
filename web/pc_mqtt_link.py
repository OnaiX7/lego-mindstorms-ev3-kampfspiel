"""Verbindung der Webseite zu einem Roboter-EV3 über den MQTT-Broker (paho-mqtt am PC).

Das ist die PC-Seite von `HostLink` aus `mqtt_link.py`: gleiches Topic, gleiches
Nachrichtenformat (`protocol.py`), gleiche Schnittstelle. Der EV3 braucht dafür
keine Änderung.
"""

import queue
import random
import threading
import time

import config
from config import (
    MQTT_BROKER_IP,
    MQTT_BROKER_PORT,
    MQTT_PASSWORD,
    MQTT_TOPIC,
    MQTT_USERNAME,
)
from protocol import Command, LinkError, PlayerTimeout, decode_reply, encode_request

POSITIONS = ("oben", "unten")  # Roboter auf dem oberen bzw. unteren Kreuz


def robot_label(slot):
    """Name für die Anzeige: "oben", oder mit eigenem Namen "Alpha (oben)"."""
    name = config.ROBOT_NAMES[slot]
    return name if name == POSITIONS[slot] else "{} ({})".format(name, POSITIONS[slot])
_CONNECT_TIMEOUT_S = 5
_KEEPALIVE_S = 30
_QOS_AT_LEAST_ONCE = 1


def create_paho_client(client_id):
    """Erzeugt einen paho-Client; funktioniert mit paho-mqtt 1.x und 2.x."""
    try:
        import paho.mqtt.client as mqtt
    except ImportError:
        raise LinkError("paho-mqtt fehlt: pip install -r requirements.txt")
    version = getattr(mqtt, "CallbackAPIVersion", None)
    if version is not None:
        return mqtt.Client(version.VERSION2, client_id=client_id)
    return mqtt.Client(client_id=client_id)


class PcHostLink:
    """Sendet Befehle an den Roboter des Kämpfers `slot` und wartet auf seine Antworten."""

    def __init__(
        self,
        slot,
        host=MQTT_BROKER_IP,
        port=MQTT_BROKER_PORT,
        username=MQTT_USERNAME,
        password=MQTT_PASSWORD,
        client_factory=create_paho_client,
    ):
        self._slot = slot
        self._host = host
        self._port = port
        self._username = username
        self._password = password
        self._client_factory = client_factory
        self._client = None
        self._inbox = queue.Queue()
        self._ready = threading.Event()
        self._connect_error = None
        self._session = random.randint(1, 999999999)
        self._next_seq = 1

    @property
    def robot_name(self):
        return "Roboter " + robot_label(self._slot)

    def connect(self):
        client_id = "pc-kampfspiel-roboter{}-{}".format(self._slot + 1, random.randint(1000, 9999))
        self._client = self._client_factory(client_id)
        if self._username is not None:
            self._client.username_pw_set(self._username, self._password)
        self._client.on_connect = self._on_connect
        self._client.on_message = self._on_message
        try:
            self._client.connect(self._host, self._port, _KEEPALIVE_S)
        except OSError as error:
            raise LinkError("MQTT-Broker {}:{} nicht erreichbar ({})".format(self._host, self._port, error))
        self._client.loop_start()
        if not self._ready.wait(_CONNECT_TIMEOUT_S):
            self.disconnect()
            raise LinkError("MQTT-Broker {}:{} antwortet nicht".format(self._host, self._port))
        if self._connect_error is not None:
            self.disconnect()
            raise LinkError("MQTT-Broker lehnt die Anmeldung ab ({})".format(self._connect_error))

    def call(self, command, args, timeout_ms):
        """Sendet einen Befehl und liefert den Wert der Antwort."""
        seq = self._take_seq()
        self._publish(encode_request(self._session, seq, command, args, self._slot))
        try:
            return self._wait_for_reply(seq, timeout_ms)
        except PlayerTimeout:
            raise PlayerTimeout("{} antwortet nicht (Befehl: {}). Siehe Display des Roboters.".format(self.robot_name, command))

    def send_end(self):
        """Sagt dem Roboter, dass das Spiel vorbei ist (nur ein Versuch)."""
        try:
            self._publish(encode_request(self._session, self._take_seq(), Command.END, [], self._slot))
        except LinkError:
            pass  # Das Spiel ist ohnehin zu Ende

    def disconnect(self):
        if self._client is None:
            return
        try:
            self._client.loop_stop()
            self._client.disconnect()
        except (OSError, ValueError):
            pass  # Beim Aufräumen ist eine bereits getrennte Verbindung kein Problem
        self._client = None

    # --- intern -----------------------------------------------------------

    def _on_connect(self, client, userdata, flags, reason, *extra):
        failed = reason.is_failure if hasattr(reason, "is_failure") else reason != 0
        if failed:
            self._connect_error = str(reason)
        else:
            client.subscribe(MQTT_TOPIC, qos=_QOS_AT_LEAST_ONCE)
        self._ready.set()

    def _on_message(self, client, userdata, message):
        self._inbox.put(message.payload.decode("utf-8", "replace"))

    def _publish(self, text):
        if self._client is None:
            raise LinkError("MQTT-Verbindung verloren")
        info = self._client.publish(MQTT_TOPIC, text, qos=_QOS_AT_LEAST_ONCE)
        if getattr(info, "rc", 0) != 0:
            raise LinkError("MQTT-Verbindung verloren")

    def _take_seq(self):
        seq = self._next_seq
        self._next_seq += 1
        return seq

    def _wait_for_reply(self, seq, timeout_ms):
        deadline = time.monotonic() + timeout_ms / 1000.0
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise PlayerTimeout("{} antwortet nicht".format(self.robot_name))
            try:
                text = self._inbox.get(timeout=remaining)
            except queue.Empty:
                continue
            reply = decode_reply(text)
            if reply is not None and reply.session == self._session and reply.seq == seq:
                return reply.value
