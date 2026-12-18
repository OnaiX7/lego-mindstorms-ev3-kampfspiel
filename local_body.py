"""Körper eines Kämpfers auf dem EV3, auf dem dieses Programm läuft."""

from fighter_body import FighterBody
from moves import get_move
from performance import Gesture, Sound


class LocalBody(FighterBody):
    def __init__(self, robot, screen, menu):
        self._robot = robot
        self._screen = screen
        self._menu = menu

    def show_status(self, name, hp, max_hp, action_text):
        self._screen.show_status(name, hp, max_hp, action_text)

    def choose_move(self, move_names):
        return self._menu.choose("Aktion waehlen", move_names)

    def choose_target(self, target_names):
        return self._menu.choose("Ziel waehlen", target_names)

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
