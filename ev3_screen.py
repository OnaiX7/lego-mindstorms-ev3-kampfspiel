"""Zeichnet die Bildschirme auf dem EV3-Display (178 x 128 Pixel).

Kampfansicht: links das Spielfeld (4 x 6 Felder à 20 Pixel), rechts Name, HP und Aktion.
"""

from config import BOARD_COLUMNS, BOARD_ROWS, MIDLINE_ROW
from text_wrap import wrap_text

_MARGIN = 4
_CHARS_PER_LINE = 21
_LINE_HEIGHT = 18

_CELL = 20
_BOARD_LEFT = 4
_BOARD_TOP = 4
_MARKER_RADIUS = 6
_MIDLINE_WIDTH = 3  # Die Mittellinie (blaues Klebeband) ist dicker gezeichnet

_PANEL_LEFT = 92
_PANEL_CHARS = 10
_PANEL_LINE_HEIGHT = 16
_PANEL_ACTION_TOP = 58
_PANEL_ACTION_LINES = 4

_BAR_LEFT = _PANEL_LEFT
_BAR_RIGHT = 172
_BAR_TOP = 36
_BAR_BOTTOM = 48
_BAR_PADDING = 2


class Ev3Screen:
    def __init__(self, ev3):
        self._screen = ev3.screen

    def show_status(self, view):
        """Kampfansicht: Spielfeld, Name, HP-Balken, HP-Zahlen und aktuelle Aktion."""
        self._screen.clear()
        self._draw_board(view.position, view.enemy_position)
        self._screen.draw_text(_PANEL_LEFT, 2, view.name)
        self._screen.draw_text(_PANEL_LEFT, 18, "HP {}/{}".format(view.hp, view.max_hp))
        self._draw_hp_bar(view.hp, view.max_hp)
        lines = wrap_text(view.text, _PANEL_CHARS)[:_PANEL_ACTION_LINES]
        self._draw_lines(lines, _PANEL_LEFT, _PANEL_ACTION_TOP, _PANEL_LINE_HEIGHT)

    def show_field_picker(self, own, enemy, allowed, cursor):
        """Spielfeld mit Cursor; Punkte markieren die Felder, auf die man laufen darf."""
        self._screen.clear()
        self._draw_board(own, enemy, allowed, cursor)
        self._draw_lines(["Wohin?", "", "Pfeile:", "Cursor", "Mitte:", "los!"], _PANEL_LEFT, 2, _PANEL_LINE_HEIGHT)

    def show_menu(self, title, items, selected):
        self._screen.clear()
        self._screen.draw_text(_MARGIN, 2, title)
        for index, item in enumerate(items):
            marker = ">" if index == selected else " "
            self._screen.draw_text(_MARGIN, 26 + index * _LINE_HEIGHT, "{} {}".format(marker, item))

    def show_message(self, lines):
        """Zeigt Textzeilen; zu lange Zeilen werden umgebrochen, "" ergibt eine Leerzeile."""
        self._screen.clear()
        wrapped = []
        for line in lines:
            wrapped.extend(wrap_text(line, _CHARS_PER_LINE) if line else [""])
        self._draw_lines(wrapped, _MARGIN, 30, _LINE_HEIGHT)

    # --- Spielfeld --------------------------------------------------------

    def _draw_board(self, own, enemy, allowed=(), cursor=None):
        self._draw_grid()
        for field in allowed:
            if field != own:
                self._draw_dot(field)
        self._draw_marker(own, filled=True)
        self._draw_marker(enemy, filled=False)
        if cursor is not None:
            self._draw_cursor(cursor)

    def _draw_grid(self):
        right = _BOARD_LEFT + BOARD_COLUMNS * _CELL
        bottom = _BOARD_TOP + BOARD_ROWS * _CELL
        for column in range(BOARD_COLUMNS + 1):
            x = _BOARD_LEFT + column * _CELL
            self._screen.draw_line(x, _BOARD_TOP, x, bottom)
        for row in range(BOARD_ROWS + 1):
            y = _BOARD_TOP + row * _CELL
            width = _MIDLINE_WIDTH if row == MIDLINE_ROW else 1
            self._screen.draw_line(_BOARD_LEFT, y, right, y, width)

    def _draw_marker(self, field, filled):
        x, y = self._cell_center(field)
        self._screen.draw_circle(x, y, _MARKER_RADIUS, fill=filled)

    def _draw_dot(self, field):
        x, y = self._cell_center(field)
        self._screen.draw_box(x - 1, y - 1, x + 1, y + 1, fill=True)

    def _draw_cursor(self, field):
        left = _BOARD_LEFT + field[0] * _CELL
        top = _BOARD_TOP + field[1] * _CELL
        self._screen.draw_box(left + 1, top + 1, left + _CELL - 1, top + _CELL - 1)
        self._screen.draw_box(left + 2, top + 2, left + _CELL - 2, top + _CELL - 2)

    def _cell_center(self, field):
        return (
            _BOARD_LEFT + field[0] * _CELL + _CELL // 2,
            _BOARD_TOP + field[1] * _CELL + _CELL // 2,
        )

    # --- Bausteine --------------------------------------------------------

    def _draw_hp_bar(self, hp, max_hp):
        self._screen.draw_box(_BAR_LEFT, _BAR_TOP, _BAR_RIGHT, _BAR_BOTTOM)
        inner_width = _BAR_RIGHT - _BAR_LEFT - 2 * _BAR_PADDING
        filled = inner_width * hp // max_hp
        if hp > 0:
            filled = max(1, filled)
        if filled > 0:
            self._screen.draw_box(
                _BAR_LEFT + _BAR_PADDING,
                _BAR_TOP + _BAR_PADDING,
                _BAR_LEFT + _BAR_PADDING + filled,
                _BAR_BOTTOM - _BAR_PADDING,
                fill=True,
            )

    def _draw_lines(self, lines, left, top, line_height):
        for index, line in enumerate(lines):
            self._screen.draw_text(left, top + index * line_height, line)
