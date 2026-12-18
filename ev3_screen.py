"""Zeichnet die Bildschirme auf dem EV3-Display (178 x 128 Pixel)."""

from text_wrap import wrap_text

_MARGIN = 4
_CHARS_PER_LINE = 21
_LINE_HEIGHT = 18

_BAR_LEFT = 4
_BAR_RIGHT = 173
_BAR_TOP = 24
_BAR_BOTTOM = 44
_BAR_PADDING = 2


class Ev3Screen:
    def __init__(self, ev3):
        self._screen = ev3.screen

    def show_status(self, name, hp, max_hp, action_text):
        """Kampfansicht: Name, HP-Balken, HP-Zahlen und aktuelle Aktion."""
        self._screen.clear()
        self._screen.draw_text(_MARGIN, 2, name)
        self._draw_hp_bar(hp, max_hp)
        self._screen.draw_text(_MARGIN, 48, "HP {}/{}".format(hp, max_hp))
        self._screen.draw_text(_MARGIN, 70, "Aktion:")
        self._draw_lines(wrap_text(action_text, _CHARS_PER_LINE)[:2], top=88)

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
        self._draw_lines(wrapped, top=30)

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

    def _draw_lines(self, lines, top):
        for index, line in enumerate(lines):
            self._screen.draw_text(_MARGIN, top + index * _LINE_HEIGHT, line)
