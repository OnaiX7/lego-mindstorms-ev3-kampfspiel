#!/usr/bin/env pybricks-micropython
"""Einstiegspunkt. Dasselbe Programm läuft auf allen EV3: Spielmodus im Menü wählen."""

from pybricks.hubs import EV3Brick
from pybricks.tools import wait

from config import ERROR_DISPLAY_MS
from ev3_menu import ButtonMenu
from ev3_robot import Ev3Robot
from ev3_screen import Ev3Screen
from local_body import LocalBody

# Die Spielmodi werden erst bei der Auswahl geladen. So läuft "Gegen Computer" auch dann,
# wenn WLAN/MQTT (umqtt) fehlt, und ein Fehler beim Laden erscheint auf dem Bildschirm.


def run_solo_mode(local_body, screen, menu):
    from solo_app import run_solo
    run_solo(local_body, screen, menu)


def run_host_mode(local_body, screen, menu):
    from host_app import run_host
    run_host(local_body, screen, menu)


def run_upper_robot(local_body, screen, menu):
    """Oberes Kreuz (Slot 0): wird von der Webseite gesteuert."""
    from client_app import run_client
    run_client(local_body, screen, menu, 0)


def run_lower_robot(local_body, screen, menu):
    """Unteres Kreuz (Slot PLAYER_SLOT): Mitspieler im 2-EV3-Modus oder von der Webseite gesteuert."""
    from client_app import run_client
    from config import PLAYER_SLOT
    run_client(local_body, screen, menu, PLAYER_SLOT)


def run_mqtt_test_mode(local_body, screen, menu):
    """Nur Nachrichten hin- und herschicken, ohne Spiel (Fehlersuche)."""
    from config import PLAYER_SLOT
    from mqtt_test_app import run_mqtt_test
    run_mqtt_test(screen, menu, PLAYER_SLOT)


# (Menütext, Programmablauf) -- alle Abläufe haben dieselbe Signatur
_MODES = (
    ("Web oben", run_upper_robot),      # Roboter auf dem oberen Kreuz, von der Webseite gesteuert
    ("Web unten", run_lower_robot),     # Roboter auf dem unteren Kreuz (auch der Mitspieler im 2-EV3-Modus)
    ("Gegen Computer", run_solo_mode),
    ("Spielleiter oben", run_host_mode),
    ("MQTT-Test", run_mqtt_test_mode),
)


def main():
    ev3 = EV3Brick()
    screen = Ev3Screen(ev3)
    menu = ButtonMenu(ev3, screen)
    local_body = LocalBody(Ev3Robot(ev3), screen, menu)
    labels = [label for label, _ in _MODES]
    _, run_mode = _MODES[menu.choose("Spielmodus", labels)]
    try:
        run_mode(local_body, screen, menu)
    except Exception as error:  # LinkError, OSError, ImportError (z. B. umqtt fehlt) ...
        print("Fehler:", type(error).__name__, error)
        screen.show_message(["Fehler:", type(error).__name__, str(error)])
        wait(ERROR_DISPLAY_MS)


main()
