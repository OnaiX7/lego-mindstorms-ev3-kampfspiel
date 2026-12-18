"""Programmablauf des Roboters, der Befehle von außen bekommt (Spielleiter-EV3 oder Webseite)."""

from body_server import BodyServer
from config import MQTT_BROKER_IP
from mqtt_link import ClientLink
from protocol import Command


def run_client(local_body, screen, menu, slot):
    """`slot` bestimmt, welcher Kämpfer dieser Roboter ist (0 = oberes Kreuz, 1 = unteres Kreuz)."""
    screen.show_message(["Verbinde mit", "MQTT-Broker", MQTT_BROKER_IP])
    link = ClientLink(slot)
    link.connect()
    waiting = ["Verbunden!", "Roboter {}".format(slot + 1), "Warte auf Start"]

    def on_request(request):
        # Nur beim Ping; die anderen Befehle zeichnen ihre eigenen Bildschirme.
        if request.command == Command.PING:
            screen.show_message(["Ping erhalten!", "Roboter {}".format(slot + 1), "Warte auf Start"])

    try:
        screen.show_message(waiting)
        BodyServer(local_body).serve(link, on_request)
        menu.wait_for_confirm()
    finally:
        link.disconnect()
