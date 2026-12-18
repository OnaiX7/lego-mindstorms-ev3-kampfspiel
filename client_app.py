"""Programmablauf des Roboters, der Befehle von außen bekommt (Spielleiter-EV3 oder Webseite)."""

from pybricks.tools import wait

from body_server import BodyServer
from config import MQTT_BROKER_IP, MQTT_TOPIC, MQTT_USERNAME, SECRETS_FOUND
from mqtt_link import ClientLink
from protocol import Command

_SETTINGS_DISPLAY_MS = 3000


def run_client(local_body, screen, menu, slot):
    """`slot` bestimmt, welcher Kämpfer dieser Roboter ist (0 = oberes Kreuz, 1 = unteres Kreuz)."""
    # Zeigt, was dieser EV3 wirklich benutzt. So fällt eine fehlende mqtt_secrets.py sofort auf.
    screen.show_message([
        "mqtt_secrets.py: " + ("ja" if SECRETS_FOUND else "FEHLT!"),
        "Broker " + str(MQTT_BROKER_IP),
        "Login " + str(MQTT_USERNAME),
        "Topic " + str(MQTT_TOPIC),
    ])
    wait(_SETTINGS_DISPLAY_MS)
    screen.show_message(["Verbinde mit", "MQTT-Broker", MQTT_BROKER_IP])
    link = ClientLink(slot)
    link.connect()
    waiting = ["Verbunden!", "Roboter {}".format(slot + 1), "Warte auf Start"]

    def on_request(request):
        # Nur beim Ping; die anderen Befehle zeichnen ihre eigenen Bildschirme.
        if request.command == Command.PING:
            screen.show_message(["Ping erhalten!", "Roboter {}".format(slot + 1), "Warte auf Start"])

    def on_error(command, text):
        screen.show_message(["Fehler bei", command, text])
        wait(4000)

    try:
        screen.show_message(waiting)
        BodyServer(local_body, on_error).serve(link, on_request)
        menu.wait_for_confirm()
    finally:
        link.disconnect()
