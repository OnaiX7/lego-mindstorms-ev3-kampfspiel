"""Programmablauf des Roboters, der Befehle von außen bekommt (Spielleiter-EV3 oder Webseite)."""

from body_server import BodyServer
from mqtt_link import ClientLink


def run_client(local_body, screen, menu, slot):
    """`slot` bestimmt, welcher Kämpfer dieser Roboter ist (0 = oberes Kreuz, 1 = unteres Kreuz)."""
    screen.show_message(["Verbinde mit", "MQTT-Broker..."])
    link = ClientLink(slot)
    link.connect()
    try:
        screen.show_message(["Verbunden!", "Warte auf Start"])
        BodyServer(local_body).serve(link)
        menu.wait_for_confirm()
    finally:
        link.disconnect()
