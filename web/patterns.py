"""Welche Felder eine Fähigkeit trifft, für die Vorschau auf der Webseite."""

from config import BOARD_COLUMNS, BOARD_ROWS


def affected_fields(move, origin):
    """Alle Felder, die `move` vom Feld `origin` aus trifft (bei Heilung nur `origin`)."""
    origin = tuple(origin)
    if move.is_heal:
        return [list(origin)]
    return [
        [column, row]
        for column in range(BOARD_COLUMNS)
        for row in range(BOARD_ROWS)
        if (column, row) != origin and move.reaches(origin, (column, row))
    ]


def field_name(field):
    """Feldname wie auf einem Schachbrett: Spalten A-D, Zeilen 1-6 (A1 = links oben)."""
    return "{}{}".format("ABCDEFGH"[field[0]], field[1] + 1)
