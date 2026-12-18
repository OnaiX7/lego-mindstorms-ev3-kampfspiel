"""Menüführung mit den EV3-Tasten (hoch/runter/links/rechts/Mitte)."""

from pybricks.parameters import Button
from pybricks.tools import wait

import board

_POLL_MS = 30


class ButtonMenu:
    def __init__(self, ev3, screen):
        self._buttons = ev3.buttons
        self._screen = screen

    def choose(self, title, items):
        """Zeigt ein Menü und liefert den Index des mit der Mitteltaste gewählten Eintrags."""
        selected = 0
        while True:
            self._screen.show_menu(title, items, selected)
            button = self._wait_for_press()
            if button == Button.UP:
                selected = (selected - 1) % len(items)
            elif button == Button.DOWN:
                selected = (selected + 1) % len(items)
            elif button == Button.CENTER:
                return selected

    def choose_field(self, own, enemy, allowed):
        """Spielfeld mit Cursor (Pfeiltasten). Mitte bestätigt, aber nur auf erlaubten Feldern."""
        cursor = own
        while True:
            self._screen.show_field_picker(own, enemy, allowed, cursor)
            button = self._wait_for_press()
            if button == Button.CENTER:
                if cursor in allowed:
                    return cursor
            else:
                cursor = _moved_cursor(cursor, button)

    def center_pressed(self):
        """Ob die Mitteltaste gerade gedrückt ist (wartet nicht)."""
        return Button.CENTER in self._buttons.pressed()

    def wait_for_confirm(self):
        """Wartet, bis die Mitteltaste gedrückt wurde."""
        while self._wait_for_press() != Button.CENTER:
            pass

    def _wait_for_press(self):
        self._wait_until_released()
        while not self._buttons.pressed():
            wait(_POLL_MS)
        button = self._buttons.pressed()[0]
        self._wait_until_released()
        return button

    def _wait_until_released(self):
        while self._buttons.pressed():
            wait(_POLL_MS)


def _moved_cursor(cursor, button):
    """Der Cursor nach einem Tastendruck; am Spielfeldrand bleibt er stehen."""
    if button == Button.UP:
        heading = board.NORTH
    elif button == Button.RIGHT:
        heading = board.EAST
    elif button == Button.DOWN:
        heading = board.SOUTH
    elif button == Button.LEFT:
        heading = board.WEST
    else:
        return cursor
    neighbor = board.step(cursor, heading)
    return neighbor if board.is_on_board(neighbor) else cursor
