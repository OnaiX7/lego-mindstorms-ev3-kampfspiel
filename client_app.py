"""Programmablauf des Mitspieler-EV3: verbinden und Befehle des Spielleiters ausführen."""

from body_server import BodyServer
from mqtt_link import ClientLink


def run_client(local_body, screen, menu):
    screen.show_message(["Verbinde mit", "MQTT-Broker..."])
    link = ClientLink()
    link.connect()
    try:
        screen.show_message(["Verbunden!", "Warte auf Start"])
        BodyServer(local_body).serve(link)
        menu.wait_for_confirm()
    finally:
        link.disconnect()
