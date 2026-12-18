#!/usr/bin/env pybricks-micropython
"""Einstiegspunkt. Dasselbe Programm läuft auf allen EV3: Rolle im Menü wählen."""

from pybricks.hubs import EV3Brick
from pybricks.tools import wait

from client_app import run_client
from config import ERROR_DISPLAY_MS
from ev3_menu import ButtonMenu
from ev3_robot import Ev3Robot
from ev3_screen import Ev3Screen
from host_app import run_host
from local_body import LocalBody
from protocol import LinkError

_ROLES = ("Spielleiter", "Mitspieler")


def main():
    ev3 = EV3Brick()
    screen = Ev3Screen(ev3)
    menu = ButtonMenu(ev3, screen)
    local_body = LocalBody(Ev3Robot(ev3), screen, menu)
    try:
        if menu.choose("Rolle waehlen", _ROLES) == 0:
            run_host(local_body, screen, menu)
        else:
            run_client(local_body, screen, menu)
    except (LinkError, OSError) as error:
        screen.show_message(["Verbindungsfehler", str(error)])
        wait(ERROR_DISPLAY_MS)


main()
