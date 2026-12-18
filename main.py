#!/usr/bin/env pybricks-micropython
"""Einstiegspunkt. Dasselbe Programm läuft auf allen EV3: Spielmodus im Menü wählen."""

from pybricks.hubs import EV3Brick
from pybricks.tools import wait

from client_app import run_client
from config import ERROR_DISPLAY_MS, PLAYER_SLOT
from ev3_menu import ButtonMenu
from ev3_robot import Ev3Robot
from ev3_screen import Ev3Screen
from host_app import run_host
from local_body import LocalBody
from protocol import LinkError
from solo_app import run_solo

def run_upper_robot(local_body, screen, menu):
    """Oberes Kreuz (Slot 0): wird von der Webseite gesteuert."""
    run_client(local_body, screen, menu, 0)


def run_lower_robot(local_body, screen, menu):
    """Unteres Kreuz (Slot 1): Mitspieler im 2-EV3-Modus oder von der Webseite gesteuert."""
    run_client(local_body, screen, menu, PLAYER_SLOT)


# (Menütext, Programmablauf) -- alle Abläufe haben dieselbe Signatur
_MODES = (
    ("Gegen Computer", run_solo),
    ("Spielleiter oben", run_host),
    ("Mitspieler unten", run_lower_robot),
    ("Web: Roboter oben", run_upper_robot),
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
    except (LinkError, OSError) as error:
        screen.show_message(["Verbindungsfehler", str(error)])
        wait(ERROR_DISPLAY_MS)


main()
