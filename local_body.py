"""Körper eines Kämpfers auf dem EV3, auf dem dieses Programm läuft."""

from fighter_body import FighterBody
from moves import get_move
from performance import Gesture, Sound


class LocalBody(FighterBody):
    def __init__(self, robot, screen, menu):
        self._robot = robot
        self._screen = screen
        self._menu = menu

    def show_status(self, view):
        self._screen.show_status(view)

    def choose_destination(self, own, enemy, allowed):
        return self._menu.choose_field(own, enemy, allowed)

    def choose_move(self, move_names):
        return self._menu.choose("Aktion waehlen", move_names)

    def walk(self, legs):
        self._robot.walk(legs)

    def turn(self, degrees):
        self._robot.turn(degrees)

    def perform(self, move_id):
        move = get_move(move_id)
        self._robot.perform(move.gesture, move.sound)

    def show_result(self, has_won):
        if has_won:
            self._screen.show_message(["GEWONNEN!", "", "Mitte = Ende"])
            self._robot.perform(Gesture.SPIN, Sound.VICTORY)
        else:
            self._screen.show_message(["VERLOREN...", "", "Mitte = Ende"])
            self._robot.perform(Gesture.BOW, Sound.DEFEAT)
