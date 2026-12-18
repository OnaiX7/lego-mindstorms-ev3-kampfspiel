"""Programmablauf eines Mitspieler-EV3: verbinden und Befehle des Spielleiters ausführen."""

from body_server import BodyServer
from bluetooth_link import ClientLink
from config import HOST_NAME

_SLOT_LABELS = ("Spieler 2", "Spieler 3", "Spieler 4")
_FIRST_CLIENT_SLOT = 1  # Slot 0 gehört dem Spielleiter


def run_client(local_body, screen, menu):
    slot = _FIRST_CLIENT_SLOT + menu.choose("Welcher Spieler?", _SLOT_LABELS)
    link = ClientLink(slot)
    screen.show_message(["Suche", "Spielleiter..."])
    link.connect(HOST_NAME)
    screen.show_message(["Verbunden!", "Warte auf Start"])
    BodyServer(local_body).serve(link)
    menu.wait_for_confirm()
