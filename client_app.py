"""Programmablauf eines Mitspieler-EV3: verbinden und Befehle des Spielleiters ausführen."""

from body_server import BodyServer
from mqtt_link import ClientLink

_SLOT_LABELS = ("Spieler 2", "Spieler 3", "Spieler 4")
_FIRST_CLIENT_SLOT = 1  # Slot 0 gehört dem Spielleiter


def run_client(local_body, screen, menu):
    slot = _FIRST_CLIENT_SLOT + menu.choose("Welcher Spieler?", _SLOT_LABELS)
    screen.show_message(["Verbinde mit", "MQTT-Broker..."])
    link = ClientLink(slot)
    link.connect()
    try:
        screen.show_message(["Verbunden!", "Warte auf Start"])
        BodyServer(local_body).serve(link)
        menu.wait_for_confirm()
    finally:
        link.disconnect()
