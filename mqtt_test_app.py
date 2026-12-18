"""Verbindungstest ohne Spiel: schickt jede Sekunde eine Nachricht und zeigt, was ankommt.

Zusammen mit `python -m tools.mqtt_monitor --test` am PC prüft das beide Richtungen:
EV3 -> Broker -> PC und PC -> Broker -> EV3. Die Mitteltaste beendet den Test.
"""

import json

from pybricks.tools import wait

from config import MQTT_BROKER_IP, MQTT_TOPIC, MQTT_USERNAME, SECRETS_FOUND
from mqtt_link import MqttChannel
from protocol import LinkError

_STEP_MS = 100
_SEND_EVERY_STEPS = 10


def run_mqtt_test(screen, menu, slot):
    screen.show_message([
        "mqtt_secrets.py: " + ("ja" if SECRETS_FOUND else "FEHLT!"),
        "Broker " + str(MQTT_BROKER_IP),
        "Login " + str(MQTT_USERNAME),
        "Topic " + str(MQTT_TOPIC),
    ])
    wait(3000)
    screen.show_message(["Verbinde ..."])
    channel = MqttChannel("ev3-kampfspiel-test{}".format(slot + 1))
    channel.connect()
    sent = 0
    received = 0
    last = "-"
    step = 0
    try:
        while not menu.center_pressed():
            if step % _SEND_EVERY_STEPS == 0:
                sent += 1
                channel.send(json.dumps({"test": "ev3-roboter{}".format(slot + 1), "n": sent}))
                _show(screen, sent, received, last)
            text = channel.receive()
            while text is not None:
                received += 1
                last = text
                _show(screen, sent, received, last)
                text = channel.receive()
            wait(_STEP_MS)
            step += 1
    except LinkError as error:
        screen.show_message(["Fehler:", str(error)])
        wait(5000)
    finally:
        channel.disconnect()


def _show(screen, sent, received, last):
    screen.show_message([
        "Gesendet: {}".format(sent),
        "Empfangen: {}".format(received),
        "Letzte:",
        last[:40],
        "Mitte = Ende",
    ])
